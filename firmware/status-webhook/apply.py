#!/usr/bin/env python3
"""Apply status-only telemetry overlay after the pinned LILYGO board patch."""
from pathlib import Path
import shutil
import sys

upstream = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent

def edit(path, old, new):
    p = upstream / path
    content = p.read_text()
    if content.count(old) != 1:
        raise SystemExit(f"Unexpected anchor count in {path}: {content.count(old)}")
    p.write_text(content.replace(old, new, 1))

shutil.copyfile(overlay / "lilygo_webhook.c", upstream / "main/lilygo_webhook.c")
edit("main/CMakeLists.txt",
     'list(APPEND srcs "lilygo_voltage.c" "lilygo_status.c")',
     'list(APPEND srcs "lilygo_voltage.c" "lilygo_status.c" "lilygo_webhook.c")\n')
# IDF evaluates component dependencies before normal CMake configuration.
# Explicit dependencies must be visible during the early expansion pass.
edit("main/CMakeLists.txt", "PRIV_REQUIRES       #",
     "PRIV_REQUIRES esp_http_client mbedtls esp_netif esp_wifi #")
edit("main/main.c", '#include "lilygo_status.h"',
     '#include "lilygo_status.h"\n#if HARDWARE_VER == WICAN_LILYGO\nvoid lilygo_webhook_start(void);\n#endif')
edit("main/main.c", 'wc_mdns_init((char*)uid, hardware_version, firmware_version);',
     'wc_mdns_init((char*)uid, hardware_version, firmware_version);\n#if HARDWARE_VER == WICAN_LILYGO\n    lilygo_webhook_start();\n#endif')
edit("CMakeLists.txt", 'set(HW_PREF "lilygo")',
     'set(HW_PREF "lilygo")\n    set(PROJECT_VER "v0.01")\n    set(LILYGO_PORT_SHA "unidentified" CACHE STRING "LILYGO project commit")\n    add_definitions(-DLILYGO_PORT_SHA="${LILYGO_PORT_SHA}")')
edit("main/config_server.c", 'cJSON_AddBoolToObject(root, "sta_connected", wifi_network_is_connected());',
     '''cJSON_AddBoolToObject(root, "sta_connected", wifi_network_is_connected());
#if HARDWARE_VER == WICAN_LILYGO
    wifi_ap_record_t ap = {0};
    if (wifi_network_is_connected() && esp_wifi_sta_get_ap_info(&ap) == ESP_OK)
        cJSON_AddNumberToObject(root, "wifi_rssi", ap.rssi);
    else
        cJSON_AddNullToObject(root, "wifi_rssi");
#endif''')
edit("main/config_server.c", 'cJSON_AddStringToObject(root, "git_version", GIT_SHA);',
     '''#if HARDWARE_VER == WICAN_LILYGO
    cJSON_AddStringToObject(root, "git_version", LILYGO_PORT_SHA);
    cJSON_AddStringToObject(root, "upstream_git_version", GIT_SHA);
    cJSON_AddStringToObject(root, "build_date", running_app_info.date);
    cJSON_AddStringToObject(root, "build_time", running_app_info.time);
    cJSON_AddStringToObject(root, "ota_slot", running ? running->label : "unknown");
#else
    cJSON_AddStringToObject(root, "git_version", GIT_SHA);
#endif''')
# Keep the existing web configuration form functional: it loads /load_config,
# not the status endpoint. The separate configuration export is still sensitive.
edit("main/config_server.c", 'char *resp_str = config_server_get_status_json(false);',
     '''#if HARDWARE_VER == WICAN_LILYGO
    char *resp_str = config_server_get_status_json(true);
#else
    char *resp_str = config_server_get_status_json(false);
#endif''')
# Preserve the non-secret status UI IP field for LILYGO, not the password.
edit("main/config_server.c", 'cJSON_AddStringToObject(root, "sta_ip", ip_str);',
     '''#if HARDWARE_VER != WICAN_LILYGO
        cJSON_AddStringToObject(root, "sta_ip", ip_str);
#endif''')
edit("main/config_server.c", 'cJSON_AddStringToObject(root, "sta_status",',
     '''#if HARDWARE_VER == WICAN_LILYGO
    cJSON_AddStringToObject(root, "sta_ip", ip_str);
#endif
    cJSON_AddStringToObject(root, "sta_status",''')
p = upstream / "sdkconfig.lilygo.defaults"
p.write_text(p.read_text() + "\nCONFIG_MBEDTLS_CERTIFICATE_BUNDLE=y\nCONFIG_MBEDTLS_CERTIFICATE_BUNDLE_DEFAULT_CMN=y\n")
