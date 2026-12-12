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
     'list(APPEND srcs "lilygo_voltage.c" "lilygo_status.c" "lilygo_webhook.c" "lilygo_soc.c" "lilygo_soc_bench.c")\n')
# IDF evaluates component dependencies before normal CMake configuration.
# Explicit dependencies must be visible during the early expansion pass.
edit("main/CMakeLists.txt", "PRIV_REQUIRES       #",
     "PRIV_REQUIRES esp_http_client mbedtls esp_netif esp_wifi #")
edit("main/main.c", '#include "lilygo_status.h"',
     '#include "lilygo_status.h"\n#if HARDWARE_VER == WICAN_LILYGO\nvoid lilygo_webhook_start(void);\nvoid lilygo_soc_rx(const twai_message_t *frame);\n#endif')
edit("main/main.c", 'wc_mdns_init((char*)uid, hardware_version, firmware_version);',
     'wc_mdns_init((char*)uid, hardware_version, firmware_version);\n#if HARDWARE_VER == WICAN_LILYGO\n    lilygo_webhook_start();\n#endif')
edit("CMakeLists.txt", 'set(HW_PREF "lilygo")',
     'set(HW_PREF "lilygo")\n    set(PROJECT_VER "v0.03")\n    set(LILYGO_PORT_SHA "unidentified" CACHE STRING "LILYGO project commit")\n    add_definitions(-DLILYGO_PORT_SHA="${LILYGO_PORT_SHA}")\n    option(LILYGO_SOC_BENCH "Isolated USB SoC bench build" OFF)\n    if(LILYGO_SOC_BENCH)\n        add_definitions(-DLILYGO_SOC_BENCH=1)\n    endif()')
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

shutil.copyfile(overlay / "kangoo_soc.h", upstream / "main/kangoo_soc.h")
shutil.copyfile(overlay / "lilygo_soc.c", upstream / "main/lilygo_soc.c")
edit("main/main.c", "while(can_receive(&rx_msg, 0) ==  ESP_OK)\n        {",
     "while(can_receive(&rx_msg, 0) ==  ESP_OK)\n        {\n#if HARDWARE_VER == WICAN_LILYGO\n            lilygo_soc_rx(&rx_msg);\n#endif")
shutil.copyfile(overlay / "local_webhook_policy.h", upstream / "components/ha_webhooks/local_webhook_policy.h")
http = "components/ha_webhooks/ha_webhooks_http.c"
edit(http, '#include "ha_webhooks.h"', '#include "ha_webhooks.h"\n#include "local_webhook_policy.h"')
edit(http, 'strlcpy(cfg.url, url->valuestring, sizeof(cfg.url));',
     '''bool preserve_local = ha_preserve_local_url(old_cfg.url, url->valuestring,
        cJSON_IsTrue(cJSON_GetObjectItem(root, "replace_url")));
    if (!preserve_local)
        strlcpy(cfg.url, url->valuestring, sizeof(cfg.url));''')
edit(http, 'cJSON_AddStringToObject(resp, "url", cfg.url);\n    cJSON_AddBoolToObject(resp, "enabled", cfg.enabled);',
     'cJSON_AddStringToObject(resp, "url", cfg.url);\n    cJSON_AddBoolToObject(resp, "local_url_preserved", preserve_local);\n    cJSON_AddBoolToObject(resp, "enabled", cfg.enabled);')
edit(http, 'ESP_LOGD(TAG, "Received request body: %s", buf);', 'ESP_LOGD(TAG, "Received webhook config request");')
edit(http, 'ESP_LOGI(TAG, "Setting webhook URL: %s", url->valuestring);', 'ESP_LOGI(TAG, "Updating webhook registration");')
edit(http, 'ESP_LOGI(TAG, "Returning webhook config: URL=%s, enabled=%s, status=%s",\n                 cfg.url, cfg.enabled ? "yes" : "no",',
     'ESP_LOGI(TAG, "Returning webhook config: enabled=%s, status=%s",\n                 cfg.enabled ? "yes" : "no",')
# Update runtime statistics atomically without replacing a new registration.
edit("components/ha_webhooks/ha_webhooks.h",
     'esp_err_t ha_webhooks_update_cache(const ha_webhook_config_t *cfg);',
     'esp_err_t ha_webhooks_update_cache(const ha_webhook_config_t *cfg);\nesp_err_t ha_webhooks_update_runtime_if_current(const ha_webhook_config_t *cfg);')
p = upstream / "components/ha_webhooks/ha_webhooks_config.c"
p.write_text(p.read_text() + '''
esp_err_t ha_webhooks_update_runtime_if_current(const ha_webhook_config_t *cfg)
{
    if (!cfg || !s_cfg_psram || !s_cfg_mutex) return ESP_ERR_INVALID_STATE;
    lock_cfg();
    if (strcmp(s_cfg_psram->url,cfg->url)!=0 ||
        s_cfg_psram->enabled!=cfg->enabled || s_cfg_psram->interval!=cfg->interval) {
        unlock_cfg();
        return ESP_ERR_INVALID_STATE;
    }
    *s_cfg_psram=*cfg;
    unlock_cfg();
    return ESP_OK;
}
''')

shutil.copyfile(overlay / "soc_bench_gate.h", upstream / "main/soc_bench_gate.h")
shutil.copyfile(overlay / "lilygo_soc_bench.c", upstream / "main/lilygo_soc_bench.c")
edit("main/main.c", "    ESP_ERROR_CHECK(lilygo_status_start());",
     """    ESP_ERROR_CHECK(lilygo_status_start());
#if defined(LILYGO_SOC_BENCH) && LILYGO_SOC_BENCH
    extern void lilygo_soc_bench_boot(void);
    lilygo_soc_bench_boot();
#endif""")
edit("main/config_server.c", '    cJSON_AddStringToObject(root, "ota_slot", running ? running->label : "unknown");',
     '''    cJSON_AddStringToObject(root, "ota_slot", running ? running->label : "unknown");
#if defined(LILYGO_SOC_BENCH) && LILYGO_SOC_BENCH
    cJSON_AddBoolToObject(root, "soc_test_build", true);
#else
    cJSON_AddBoolToObject(root, "soc_test_build", false);
#endif''')
