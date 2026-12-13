#!/usr/bin/env python3
"""Wire the native Espressif HTTPS OTA component into the LILYGO target."""
from pathlib import Path
import re
import json
import shutil
import sys
root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent
def edit(path, old, new, count=1):
    p = root / path
    s = p.read_text()
    if s.count(old) != count:
        raise SystemExit(f"Unexpected OTA anchor: {path} {old[:80]!r}: {s.count(old)}")
    p.write_text(s.replace(old, new))
shutil.copyfile(overlay / "lilygo_online_ota.c", root / "main/lilygo_online_ota.c")
profile = json.loads((overlay.parents[1] / "vehicle_profiles/kangoo-ze33-v011-car-data.json").read_text(encoding="utf-8"))
# JSON is ASCII-escaped before converting to a C literal, including the degree sign.
payload = json.dumps(profile, ensure_ascii=True, separators=(",", ":"))
(root / "main/kangoo_v011_profile.h").write_text("static const char kangoo_v011_profile[] = " + json.dumps(payload) + ";\n")
cells = json.loads((overlay.parents[1] / "vehicle_profiles/kangoo-ze33-v012-cells.json").read_text(encoding="utf-8"))
payload = json.dumps(cells, ensure_ascii=True, separators=(",", ":"))
(root / "main/kangoo_v012_cells.h").write_text("static const char kangoo_v012_cells[] = " + json.dumps(payload) + ";\n")
counters = json.loads((overlay.parents[1] / "vehicle_profiles/kangoo-ze33-v020-bms-counters.json").read_text(encoding="utf-8"))
payload = json.dumps(counters, ensure_ascii=True, separators=(",", ":"))
(root / "main/kangoo_v020_counters.h").write_text("static const char kangoo_v020_counters[] = " + json.dumps(payload) + ";\n")
edit("main/CMakeLists.txt", '"lilygo_webhook.c" "lilygo_soc.c"',
     '"lilygo_webhook.c" "lilygo_soc.c" "lilygo_online_ota.c"')
edit("main/CMakeLists.txt", "PRIV_REQUIRES esp_http_client mbedtls esp_netif esp_wifi",
     "PRIV_REQUIRES esp_http_client esp_https_ota mbedtls esp_netif esp_wifi")
edit("main/config_server.c", '#include "esp_ota_ops.h"',
     '#include "esp_ota_ops.h"\nvoid lilygo_ota_register(httpd_handle_t server);\nesp_err_t lilygo_ota_upload(httpd_req_t *req);')
# Remove fragile multipart OTA parser from this LILYGO build. Retain the old URL
# as the new raw BIN endpoint; old multipart clients are rejected.
p = root / "main/config_server.c"
s = p.read_text()
pattern = r"static esp_err_t upload_post_handler\(httpd_req_t \*req\)\n\{.*?(?=\nstatic esp_err_t upload_car_data_handler)"
s, n = re.subn(pattern, '''static esp_err_t upload_post_handler(httpd_req_t *req)
{
    return lilygo_ota_upload(req);
}
''', s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("OTA upload handler not found")
p.write_text(s)
edit("main/config_server.c", "config.max_uri_handlers = 32;", "config.max_uri_handlers = 40;", 2)
edit("main/config_server.c", "httpd_register_uri_handler(server, &file_upload);",
     "httpd_register_uri_handler(server, &file_upload);\n        lilygo_ota_register(server);", 2)
edit("main/main.c", "\tesp_ota_mark_app_valid_cancel_rollback();",
     "\t/* Deferred until local initialization has passed. */")
edit("main/main.c", "void app_main(void)\n{", "void lilygo_ota_init(void);\nvoid app_main(void)\n{")
edit("main/main.c", 'esp_log_level_set("*", ESP_LOG_NONE);',
     'lilygo_ota_init();\n\tesp_log_level_set("*", ESP_LOG_NONE);')
p = root / "main/homepage_full.html"
s = p.read_text()
pattern = r'<form id="ota_form" action="/upload/ota\.bin".*?</form>'
ui = (overlay / "github_ota_ui.html").read_text()
s, n = re.subn(pattern, lambda _: ui, s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Firmware update form not found")
p.write_text(s)
