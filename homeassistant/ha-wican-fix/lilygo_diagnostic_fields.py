"""Allowlisted diagnostic fields from WiCAN-LILYGO v0.17/v0.18."""
from math import isfinite

# (key suffix, name, source, JSON path, type, unit)
FIELDS = []
def add(key, name, source, path, kind="text", unit=None):
    FIELDS.append((key, name, source, tuple(path.split(".")), kind, unit))

for key, name, kind, unit in (
    ("fw_version", "Firmware version", "text", None),
    ("hw_version", "Hardware version", "text", None),
    ("git_version", "Firmware commit", "text", None),
    ("upstream_git_version", "Upstream commit", "text", None),
    ("build_date", "Build date", "text", None),
    ("build_time", "Build time", "text", None),
    ("ota_slot", "Running OTA slot", "text", None),
    ("can_mode", "CAN mode", "text", None),
    ("can_datarate", "CAN bitrate", "text", None),
    ("protocol", "CAN protocol", "text", None),
    ("sta_connected", "WLAN connected", "bool", None),
    ("sta_status", "WLAN station status", "text", None),
    ("autopid_enabled", "AutoPID active", "bool", None),
    ("uptime_sec", "Uptime seconds", "number", "s"),
    ("soc_test_build", "SOC test build", "bool", None),
):
    add("status_" + key, name, "push", key, kind, unit)

for key in ("tx_attempts", "tx_accepted_by_driver", "tx_rejected",
            "rx_frames_since_boot", "pid_attempts", "matching_can_responses",
            "rx_queue_len"):
    add("can_" + key, "CAN " + key.replace("_", " "), "status",
        "can_diagnostics." + key, "number")
for key in ("last_tx_error", "last_tx_reason", "autopid_stage", "last_response",
            "twai_status_result"):
    add("can_" + key, "CAN " + key.replace("_", " "), "status",
        "can_diagnostics." + key)
add("can_fault_latched", "CAN fault latched", "status",
    "can_diagnostics.fault_latched", "bool")
for key in ("state", "tx_error_counter", "rx_error_counter", "tx_failed_count",
            "rx_missed_count", "rx_overrun_count", "arb_lost_count",
            "bus_error_count", "msgs_to_tx", "msgs_to_rx"):
    add("twai_" + key, "TWAI " + key.replace("_", " "), "status",
        "can_diagnostics.twai." + key, "number")
for key, kind, unit in (("state", "text", None), ("session_limit_sec", "number", "s"),
                       ("reply_timeout_sec", "number", "s"),
                       ("session_elapsed_sec", "number", "s"),
                       ("vehicle_awake_detection_verified", "bool", None)):
    add("poll_" + key, "Polling " + key.replace("_", " "), "status",
        "polling_diagnostics." + key, kind, unit)
for group in ("2141", "2142", "2104"):
    for key, kind in (("result", "text"), ("wire_result", "text"),
                      ("attempts", "number"), ("decoded", "number"),
                      ("accepted_frames", "number"), ("declared_bytes", "number")):
        add("lbc_" + group + "_" + key, "LBC " + group + " " + key.replace("_", " "),
            "status", "lbc_diagnostics." + group + "." + key, kind,
            "B" if key == "declared_bytes" else None)
add("lbc_temperature_offset_verified", "LBC temperature offset verified", "status",
    "lbc_diagnostics.temperature_offset_verified", "bool")
for key, kind, unit in (
    ("current", "text", None), ("latest", "text", None), ("phase", "text", None),
    ("progress", "number", "%"), ("busy", "bool", None),
    ("available", "bool", None), ("maintenance_requested", "bool", None),
    ("controller_stopped", "bool", None), ("error", "text", None),
    ("free_heap", "number", "B"), ("min_heap", "number", "B"),
    ("largest_internal_block", "number", "B"), ("running_slot", "text", None),
    ("running_state", "number", None), ("boot_slot", "text", None),
    ("reset_reason", "number", None),
):
    add("ota_" + key, "OTA " + key.replace("_", " "), "firmware", key, kind, unit)
for key in ("http_status", "redirects", "tls_error", "tls_verify_flags",
            "heap_before", "heap_min_sampled", "heap_after",
            "largest_block_min_sampled", "received_bytes", "expected_bytes"):
    add("ota_" + key, "OTA " + key.replace("_", " "), "firmware",
        "ota_diagnostics." + key, "number",
        "B" if "heap" in key or "block" in key or "bytes" in key else None)
for stage in ("profile_begin", "profile_parsed", "lbc_begin", "webhook_body", "ota_end"):
    for key in ("free_min_sampled", "largest_internal_min_sampled"):
        add("heap_" + stage + "_" + key, "Heap " + stage + " " + key.replace("_", " "),
            "status", "heap_diagnostics." + stage + "." + key, "number", "B")

def extract(data, path, kind):
    for key in path:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    if kind == "bool":
        return ("on" if data else "off") if isinstance(data, bool) else None
    if kind == "number":
        return data if type(data) in (int, float) and isfinite(data) else None
    if kind == "text":
        return data[:255] if isinstance(data, str) and data else None
    return None

def decode(source, payload):
    """Missing or invalid fields are explicitly cleared, not retained as fresh."""
    return {key: extract(payload, path, kind)
            for key, _, src, path, kind, _ in FIELDS if src == source}
