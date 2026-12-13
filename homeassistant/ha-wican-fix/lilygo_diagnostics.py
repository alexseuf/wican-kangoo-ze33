"""Local read-only diagnostics overlay for the pinned HA WiCAN integration."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import ipaddress
import json
from time import monotonic

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.event import async_track_time_interval
from yarl import URL

from .const import DOMAIN
from .entity import WiCANEntity
from .lilygo_diagnostic_fields import FIELDS, decode

class Diagnostics:
    def __init__(self, hass, entry, poll_http):
        self.hass = hass
        self.entry = entry
        self.poll_http = poll_http
        self.closed = False
        self.entities = []
        self.values = {}
        self.timestamps = {}
        self.last_push = None
        self.last_attempt = -1e9
        self.lock = asyncio.Lock()

    @callback
    def push(self, webhook_id, data):
        if self.closed or webhook_id != self.entry.runtime_data.webhook_id:
            return
        status = data.get("status")
        if not isinstance(status, dict):
            return
        self.last_push = monotonic()
        self.publish("push", status)

    @callback
    def publish(self, source, payload):
        if self.closed:
            return
        self.values.update(decode(source, payload))
        self.timestamps[source] = monotonic()
        for entity in self.entities:
            if entity.source == source and entity.ready:
                entity.async_write_ha_state()

    def fresh(self, source):
        age = monotonic() - self.timestamps.get(source, -1e9)
        if source == "push":
            return age <= max(45, 3 * self.entry.runtime_data.post_interval)
        return age <= 300

    @callback
    def expire(self, _now):
        for entity in self.entities:
            if entity.ready and entity.was_available != entity.available:
                entity.async_write_ha_state()

    def base_url(self):
        raw = self.entry.runtime_data.device_host or self.entry.data.get("host")
        if not raw:
            raw = self.entry.runtime_data.device_ip or self.entry.data.get("ip")
        if not isinstance(raw, str) or not raw:
            return None
        url = URL(raw if "://" in raw else "http://" + raw)
        if url.scheme not in ("http", "https") or url.user or url.password or not url.host:
            return None
        try:
            if not ipaddress.ip_address(url.host).is_private:
                return None
        except ValueError:
            if not url.host.lower().endswith(".local"):
                return None
        return url.with_path("/").with_query(None).with_fragment(None)

    async def get_json(self, session, base, path):
        # Only the two explicitly allowed read-only firmware endpoints.
        if path not in ("/firmware", "/check_status"):
            raise ValueError("Unexpected diagnostic endpoint")
        async with session.get(base.with_path(path), allow_redirects=False,
                               timeout=4) as response:
            if response.status != 200:
                raise ValueError("Diagnostic HTTP status")
            chunks = bytearray()
            async for chunk in response.content.iter_chunked(4096):
                chunks.extend(chunk)
                if len(chunks) > 65536:
                    raise ValueError("Diagnostic payload too large")
            data = json.loads(chunks)
            if not isinstance(data, dict):
                raise ValueError("Diagnostic payload not an object")
            return data

    async def refresh(self, _now=None):
        # No background HTTP unless explicitly enabled by installation flag.
        # Never probe a sleeping/offline device merely to wake it up.
        if self.closed or self.lock.locked() or self.last_push is None:
            return
        if monotonic() - self.last_push > max(45, 3 * self.entry.runtime_data.post_interval):
            return
        if monotonic() - self.last_attempt < 30:
            return
        async with self.lock:
            self.last_attempt = monotonic()
            try:
                base = self.base_url()
                if base is None:
                    raise ValueError("No permitted local WiCAN host")
                session = async_get_clientsession(self.hass)
                fw = await self.get_json(session, base, "/firmware")
                # A GET itself is not guaranteed harmless to heap pressure during
                # OTA. Do not fetch the larger status JSON while maintenance is active.
                if fw.get("busy") is not False or fw.get("maintenance_requested") is not False:
                    raise ValueError("OTA busy, maintenance active or unsupported response")
                if self.closed:
                    return
                status = await self.get_json(session, base, "/check_status")
                identity = self.entry.data.get("device_id")
                if not identity or status.get("device_id") != identity:
                    raise ValueError("Diagnostic device identity mismatch")
                if not isinstance(status.get("hw_version"), str) or "lilygo" not in status["hw_version"].lower():
                    raise ValueError("Unexpected diagnostic hardware")
                if fw.get("current") != status.get("fw_version"):
                    raise ValueError("Firmware changed during diagnostic read")
            except (OSError, ValueError, TimeoutError, asyncio.TimeoutError):
                self.publish("status", {})
                self.publish("firmware", {})
                return
            # aiohttp transport exceptions not derived from OSError on all versions.
            except Exception:
                self.publish("status", {})
                self.publish("firmware", {})
                return
            if not self.closed:
                self.publish("status", status)
                self.publish("firmware", fw)

class DiagnosticSensor(WiCANEntity, SensorEntity):
    _attr_should_poll = False
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry, manager, field):
        key, name, source, _, kind, unit = field
        super().__init__(entry, SensorEntityDescription(
            key="lilygo_diag_" + key, name="LILYGO diag " + name,
            native_unit_of_measurement=unit))
        self._attr_name = "LILYGO diag " + name
        self.manager = manager
        self.key = key
        self.source = source
        self.ready = False
        self.was_available = False

    @property
    def native_value(self):
        return self.manager.values.get(self.key) if self.available else None

    @property
    def available(self):
        value = self.manager.values.get(self.key)
        return value is not None and self.manager.fresh(self.source)

    @callback
    def _handle_coordinator_update(self):
        # Do not refresh diagnostic age on the upstream coordinator's cached updates.
        pass

    @callback
    def _async_handle_event(self, webhook_id, data):
        # One shared subscription handles the actual accepted webhook.
        pass

    def async_write_ha_state(self):
        self.was_available = self.available
        super().async_write_ha_state()

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.ready = True
        self.async_write_ha_state()

    async def async_will_remove_from_hass(self):
        self.ready = False
        await super().async_will_remove_from_hass()

    async def async_update(self):
        # Explicit homeassistant.update_entity on any direct diagnostic sensor.
        if self.source != "push":
            await self.manager.refresh()

@callback
def async_setup_diagnostics(hass, entry, async_add_entities, poll_http=False):
    if "lilygo" not in str(entry.data.get("hw_version", "")).lower():
        return
    manager = Diagnostics(hass, entry, poll_http)
    manager.entities = [DiagnosticSensor(entry, manager, field) for field in FIELDS]
    unsub_push = async_dispatcher_connect(hass, DOMAIN, manager.push)
    unsub_expire = async_track_time_interval(hass, manager.expire, timedelta(seconds=30))
    unsub_poll = (async_track_time_interval(hass, manager.refresh, timedelta(seconds=120))
                  if poll_http else None)

    @callback
    def cleanup():
        manager.closed = True
        unsub_push()
        unsub_expire()
        if unsub_poll is not None:
            unsub_poll()

    entry.async_on_unload(cleanup)
    async_add_entities(manager.entities)
