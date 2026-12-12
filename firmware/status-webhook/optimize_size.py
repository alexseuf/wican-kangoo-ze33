#!/usr/bin/env python3
"""LILYGO-only size overlay on pinned upstream + board/status patches."""
from pathlib import Path
import gzip
import hashlib
import re
import sys

root = Path(sys.argv[1])

def edit(path, old, new):
    p = root / path
    text = p.read_text()
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected anchor count {path}: {text.count(old)} for {old[:80]!r}")
    p.write_text(text.replace(old, new, 1))

# Keep the public BLE API for existing call sites, but remove every BT stack call.
# This overlay is only run for the LILYGO build.
edit("main/CMakeLists.txt", '"ble.c"', '"lilygo_ble_disabled.c"')
edit("main/CMakeLists.txt", "esp_http_server bt spiffs", "esp_http_server spiffs")
(root / "main/lilygo_ble_disabled.c").write_text('''// SPDX-License-Identifier: GPL-3.0-only
#include <stdbool.h>
#include <stdint.h>
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "ble.h"
void ble_init(QueueHandle_t *tx, QueueHandle_t *rx, uint8_t led, int passkey, uint8_t *uid)
{ (void)tx; (void)rx; (void)led; (void)passkey; (void)uid; }
bool ble_connected(void) { return false; }
bool ble_tx_ready(void) { return false; }
void ble_send(uint8_t *buf, uint8_t len) { (void)buf; (void)len; }
void ble_disable(void) {}
void ble_enable(void) {}
''')
p = root / "sdkconfig.lilygo.defaults"
cfg = p.read_text()
for symbol in ("CONFIG_BT_ENABLED", "CONFIG_BT_BLUEDROID_ENABLED", "CONFIG_BTDM_CTRL_MODE_BLE_ONLY"):
    cfg, count = re.subn(r"^" + symbol + r"=.*\n", "", cfg, flags=re.M)
    if count != 1:
        raise SystemExit(f"Unexpected {symbol} default")
p.write_text(cfg + "\n# CONFIG_BT_ENABLED is not set\n")
# Also force the runtime config false even if an old configuration has BLE on.
# In upstream MQTT enabling depends on this getter.
edit("main/config_server.c", 'int8_t config_server_get_ble_config(void)\n{\n',
     'int8_t config_server_get_ble_config(void)\n{\n    return 0; // LILYGO build has no Bluetooth stack\n')
edit("main/config_server.c", 'strcpy(device_config.ble_status, key->valuestring);',
     'strcpy(device_config.ble_status, "disable");')
edit("main/config_server.c", 'void config_server_set_ble_config(uint8_t b)\n{\n',
     'void config_server_set_ble_config(uint8_t b)\n{\n    (void)b;\n    return; // Cannot enable Bluetooth in this build\n')
# Present actual runtime setting to the original page instead of stale file value.
edit("main/config_server.c", '''    const char* resp_str = (const char*)device_config_file;
\thttpd_resp_set_type(req, "application/json");
    httpd_resp_send(req, (const char*)resp_str, HTTPD_RESP_USE_STRLEN);
    ESP_LOGI(TAG, "device_config_file: %s", device_config_file);''',
     '''    cJSON *cfg = cJSON_Parse(device_config_file);
    if (!cfg) return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR, "Invalid configuration");
    cJSON *ble = cJSON_GetObjectItemCaseSensitive(cfg, "ble_status");
    if (cJSON_IsString(ble)) cJSON_SetValuestring(ble, "disable");
    char *resp_str = cJSON_PrintUnformatted(cfg);
    cJSON_Delete(cfg);
    if (!resp_str) return httpd_resp_send_500(req);
    httpd_resp_set_type(req, "application/json");
    esp_err_t sent = httpd_resp_send(req, resp_str, HTTPD_RESP_USE_STRLEN);
    free(resp_str);
    if (sent != ESP_OK) return sent;''')
# Preserve all original HTML/CSS/JS except disable the unavailable BLE option.
html = root / "main/homepage_full.html"
raw = html.read_bytes()
old = b'<select name="ble_status" id="ble_status">'
if raw.count(old) != 1:
    raise SystemExit("Unexpected BLE UI anchor")
start = raw.index(old)
end = raw.index(b"</select>", start)
part = raw[start:end]
option = b'<option value="enable">Enable</option>'
if part.count(option) != 1:
    raise SystemExit("Unexpected BLE enable option")
part = part.replace(option, b'<option value="enable" disabled>Unavailable on LILYGO</option>')
new = raw[:start] + part + raw[end:]
compressed = gzip.compress(new, compresslevel=9, mtime=0)
assert gzip.decompress(compressed) == new
(root / "main/homepage_full.html.gz").write_bytes(compressed)
edit("main/CMakeLists.txt", 'EMBED_FILES "homepage_full.html"', 'EMBED_FILES "homepage_full.html.gz"')
edit("main/config_server.c", '_binary_homepage_full_html_start', '_binary_homepage_full_html_gz_start')
edit("main/config_server.c", '_binary_homepage_full_html_end', '_binary_homepage_full_html_gz_end')
edit("main/config_server.c", '''static esp_err_t index_handler(httpd_req_t *req)
{
    httpd_resp_set_type(req, "text/html");''',
     '''static esp_err_t index_handler(httpd_req_t *req)
{
    // All supported modern browsers advertise gzip. Clients without gzip
    // support can still use the unchanged JSON API and OTA endpoints.
    char encoding[256] = {0};
    size_t n = httpd_req_get_hdr_value_len(req, "Accept-Encoding");
    if (n >= sizeof(encoding) ||
        (n && httpd_req_get_hdr_value_str(req, "Accept-Encoding", encoding, sizeof(encoding)) != ESP_OK))
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid Accept-Encoding");
    if (n && !strstr(encoding, "gzip") && !strstr(encoding, "*")) {
        httpd_resp_set_status(req, "406 Not Acceptable");
        return httpd_resp_sendstr(req, "This firmware serves the WiCAN page with gzip compression. Use a gzip-capable browser.");
    }
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    httpd_resp_set_hdr(req, "Content-Encoding", "gzip");
    httpd_resp_set_hdr(req, "Vary", "Accept-Encoding");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");''')
# Persist reproducible byte sizes for CI artifact reporting.
report = f"original_html_bytes={len(raw)}\nmodified_html_bytes={len(new)}\ngzip_bytes={len(compressed)}\nhtml_flash_saving_bytes={len(raw)-len(compressed)}\ngzip_sha256={hashlib.sha256(compressed).hexdigest()}\n"
(root / "lilygo-size-report.txt").write_text(report)
print(report, end="")
