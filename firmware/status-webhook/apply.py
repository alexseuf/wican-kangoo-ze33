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
     'list(APPEND srcs "lilygo_voltage.c" "lilygo_status.c" "lilygo_webhook.c" "lilygo_soc.c")\n')
# IDF evaluates component dependencies before normal CMake configuration.
# Explicit dependencies must be visible during the early expansion pass.
edit("main/CMakeLists.txt", "PRIV_REQUIRES       #",
     "PRIV_REQUIRES esp_http_client mbedtls esp_netif esp_wifi #")
edit("main/main.c", '#include "lilygo_status.h"',
     '#include "lilygo_status.h"\n#if HARDWARE_VER == WICAN_LILYGO\nvoid lilygo_webhook_start(void);\nvoid lilygo_soc_rx(const twai_message_t *frame);\n#endif')
edit("main/main.c", 'wc_mdns_init((char*)uid, hardware_version, firmware_version);',
     'wc_mdns_init((char*)uid, hardware_version, firmware_version);\n#if HARDWARE_VER == WICAN_LILYGO\n    lilygo_webhook_start();\n#endif')
edit("CMakeLists.txt", 'set(HW_PREF "lilygo")',
     'set(HW_PREF "lilygo")\n    set(PROJECT_VER "v0.15")\n    set(LILYGO_PORT_SHA "unidentified" CACHE STRING "LILYGO project commit")\n    add_definitions(-DLILYGO_PORT_SHA="${LILYGO_PORT_SHA}")\n    option(LILYGO_SOC_BENCH "Isolated USB SoC bench build" OFF)\n    if(LILYGO_SOC_BENCH)\n        add_definitions(-DLILYGO_SOC_BENCH=1)\n    endif()')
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


# v0.05: return to the original WiCAN transport and configuration. No separate
# diagnostic driver or test firmware is built. Normal mode requires the saved
# AutoPID + Normal configuration; all other protocols stay receive-only.
edit("main/main.c", """    if (protocol == AUTO_PID) {
        protocol = SLCAN;
    }""", """    if (protocol == AUTO_PID && config_server_get_can_mode() != CAN_NORMAL) {
        protocol = SLCAN;
    }""")
edit("main/main.c", "void lilygo_webhook_start(void);", """void lilygo_webhook_start(void);
bool lilygo_autopid_active(void);""")
# Define after app_main, so the existing runtime protocol variable is in scope.
p = upstream / "main/main.c"
p.write_text(p.read_text() + """
#if HARDWARE_VER == WICAN_LILYGO
bool lilygo_autopid_active(void)
{
    return protocol == AUTO_PID;
}
#endif
""")
edit("main/can.c", '#include "hw_config.h"', '''#include "hw_config.h"
#if HARDWARE_VER == WICAN_LILYGO
#include "config_server.h"
static TaskHandle_t lilygo_autopid_owner;
static bool lilygo_tx_fault;
void lilygo_can_autopid_owner(void);
void lilygo_can_autopid_owner(void)
{
    lilygo_autopid_owner = xTaskGetCurrentTaskHandle();
}
#endif''')
edit("main/can.c", '''#if HARDWARE_VER != WICAN_LILYGO
static const twai_general_config_t g_config_normal = TWAI_GENERAL_CONFIG_DEFAULT(TX_GPIO_NUM, RX_GPIO_NUM, TWAI_MODE_NORMAL);
static const twai_general_config_t g_config_silent = TWAI_GENERAL_CONFIG_DEFAULT(TX_GPIO_NUM, RX_GPIO_NUM, TWAI_MODE_LISTEN_ONLY);
#endif''', '''static const twai_general_config_t g_config_normal = TWAI_GENERAL_CONFIG_DEFAULT(TX_GPIO_NUM, RX_GPIO_NUM, TWAI_MODE_NORMAL);
static const twai_general_config_t g_config_silent = TWAI_GENERAL_CONFIG_DEFAULT(TX_GPIO_NUM, RX_GPIO_NUM, TWAI_MODE_LISTEN_ONLY);''')
edit("main/can.c", '''#if HARDWARE_VER == WICAN_LILYGO
    twai_general_config_t passive = TWAI_GENERAL_CONFIG_DEFAULT(TX_GPIO_NUM, RX_GPIO_NUM, TWAI_MODE_LISTEN_ONLY);
    passive.tx_queue_len = 0;
    ESP_ERROR_CHECK(twai_driver_install(&passive, t_config, &f_config));
#else
	if(can_cfg.silent)''', '''#if HARDWARE_VER == WICAN_LILYGO
    if (config_server_protocol() != AUTO_PID ||
        config_server_get_can_mode() != CAN_NORMAL || lilygo_tx_fault)
        can_cfg.silent = 1;
#endif
	if(can_cfg.silent)''')
edit("main/can.c", "\n#endif\n\ttwai_start();", "\n\ttwai_start();") if False else None
edit("main/can.c", "\n#endif\n\tESP_ERROR_CHECK(twai_start());", "\n\tESP_ERROR_CHECK(twai_start());")
# Keep the original TWAI send path and arbitration behavior. Only the original
# AutoPID task can send. EVC physical read-only UDS and its ISO-TP flow control.
edit("main/can.c", '''#if HARDWARE_VER == WICAN_LILYGO
    (void)message;
    (void)ticks_to_wait;
    return ESP_ERR_NOT_SUPPORTED;
#else''', '''#if HARDWARE_VER == WICAN_LILYGO
    if (!message || !lilygo_autopid_owner ||
        xTaskGetCurrentTaskHandle() != lilygo_autopid_owner ||
        config_server_protocol() != AUTO_PID ||
        config_server_get_can_mode() != CAN_NORMAL ||
        can_cfg.silent || lilygo_tx_fault ||
        message->extd || message->rtr || message->identifier != 0x7E4 ||
        message->data_length_code != 8 ||
        !((message->data[0] == 3 && message->data[1] == 0x22) ||
          message->data[0] == 0x30))
        return ESP_ERR_NOT_SUPPORTED;
    twai_status_info_t status = {0};
    if (twai_get_status_info(&status) != ESP_OK ||
        status.state != TWAI_STATE_RUNNING || status.bus_error_count ||
        status.tx_failed_count || status.tx_error_counter ||
        status.rx_error_counter || status.rx_missed_count ||
        status.rx_overrun_count) {
        lilygo_tx_fault = true;
        return ESP_ERR_INVALID_STATE;
    }
#endif''')
edit("main/can.c", "\telse return ESP_ERR_INVALID_STATE;\n#endif\n}", "\telse return ESP_ERR_INVALID_STATE;\n}")
# Upstream's stack frame is otherwise partly uninitialized (ss/self flags).
# Zero-init on the LILYGO port before the native ELM327 code fills it.
p = upstream / "main/elm327.c"
s = p.read_text()
s = s.replace("twai_message_t txframe;", "twai_message_t txframe = {0};")
p.write_text(s)
edit("main/autopid.c", '''static void autopid_task(void *pvParameters)
{''', '''static void autopid_task(void *pvParameters)
{
#if HARDWARE_VER == WICAN_LILYGO
    extern void lilygo_can_autopid_owner(void);
    lilygo_can_autopid_owner();
#endif''')
# The original API normally requests a scan when polling is disabled. A HA
# status push must not trigger a scan. Reuse the native snapshot serialization.
edit("main/autopid.c", '''char *autopid_data_read(void)
{
    static char *json_str = NULL;''', '''static char *autopid_data_read_internal(bool request)
{
    char *json_str = NULL;''')
edit("main/autopid.c", '''    // Only set request bit and wait if polling is disabled
    if (xEventGroupGetBits(xautopid_event_group) & AUTOPID_POLLING_DISABLED_BIT) {''', '''    // Only explicit data reads may request a scan when polling is disabled.
    if (request && (xEventGroupGetBits(xautopid_event_group) & AUTOPID_POLLING_DISABLED_BIT)) {''')
edit("main/autopid.c", "void autopid_data_publish(void) {", '''char *autopid_data_read(void)
{
    return autopid_data_read_internal(true);
}

char *autopid_data_snapshot(void)
{
    return autopid_data_read_internal(false);
}

void autopid_data_publish(void) {''')
edit("main/autopid.h", "char *autopid_data_read(void);", "char *autopid_data_read(void);\nchar *autopid_data_snapshot(void);")
edit("main/autopid.c", "    static char *response_str;\n\n    // Check if all_pids", "    char *response_str;\n\n    // Check if all_pids")
# Do not retain the last value after a failed poll.
edit("main/autopid.c", "                    wc_timer_set(&param->timer, param->period);", """                    wc_timer_set(&param->timer, param->period);
#if HARDWARE_VER == WICAN_LILYGO
                    param->value = FLT_MAX;
                    param->failed = true;
#endif""")
# Use exactly one HA publisher, the existing LILYGO HTTP(S) transport.
edit("main/autopid.c", '''    if(config_server_get_webhook_en())
    {
        xTaskCreate(autopid_webhook_task,''', '''    if(config_server_get_webhook_en() && HARDWARE_VER != WICAN_LILYGO)
    {
        xTaskCreate(autopid_webhook_task,''')
# Passive factory defaults, even after erasing configuration.
edit("main/config_server.c", r'\"can_mode\":\"normal\"', r'\"can_mode\":\"silent\"')

# v0.06: diagnostics only; no replacement CAN/ISO-TP implementation.
import subprocess
subprocess.run([sys.executable, str(overlay / "diagnose_can.py"), str(upstream)], check=True)

# Native ESP-IDF HTTPS OTA, GitHub release channel; no CAN changes.
subprocess.run([sys.executable, str(overlay / "apply_online_ota.py"), str(upstream)], check=True)

# Optional LBC group profile; native ELM327 and AutoPID remain the transport.
subprocess.run([sys.executable, str(overlay / "apply_lbc.py"), str(upstream)], check=True)

# Preserve grouped PID storage and offer explicit local catalog import.
subprocess.run([sys.executable, str(overlay / "apply_profile_ui.py"), str(upstream)], check=True)

# v0.14: bounded heap stage measurements and webhook allocation reduction.
subprocess.run([sys.executable, str(overlay / "apply_heap_diag.py"), str(upstream)], check=True)

# v0.15: bounded native polling and software-only OTA maintenance.
subprocess.run([sys.executable, str(overlay / "apply_runtime.py"), str(upstream)], check=True)
