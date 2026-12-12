// SPDX-License-Identifier: GPL-3.0-only
// LILYGO status-only HA push. No CAN calls, no AutoPID initialization.
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_http_client.h"
#include "esp_crt_bundle.h"
#include "esp_netif_sntp.h"
#include "sdkconfig.h"
#include "cJSON.h"
#include "config_server.h"
#include "ha_webhooks.h"
#include "wifi_network.h"
#include "kangoo_soc.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "autopid.h"
bool lilygo_autopid_active(void);
kangoo_soc_t lilygo_soc_snapshot(void);
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

static void utc_now(char *out, size_t size)
{
    time_t now = time(NULL);
    struct tm tm;
    if (now < 1700000000 || !gmtime_r(&now, &tm)) {
        out[0] = '\0';
        return;
    }
    strftime(out, size, "%Y-%m-%dT%H:%M:%SZ", &tm);
}

static char *make_body(void)
{
    char *raw = config_server_get_status_json(true);
    cJSON *all = raw ? cJSON_Parse(raw) : NULL;
    free(raw);
    cJSON *root = cJSON_CreateObject();
    cJSON *status = cJSON_CreateObject();
    if (!all || !root || !status) {
        cJSON_Delete(all);
        cJSON_Delete(root);
        cJSON_Delete(status);
        return NULL;
    }
    static const char *keys[] = {
        "wifi_mode", "sta_status", "sta_connected", "wifi_rssi", "ble_status", "batt_voltage",
        "uptime", "fw_version", "hw_version", "git_version", "upstream_git_version",
        "build_date", "build_time", "ota_slot", "device_id", "mdns",
        "can_mode", "can_datarate", "protocol", "timestamp", "soc_test_build"
    };
    for (size_t i = 0; i < sizeof(keys) / sizeof(keys[0]); ++i) {
        const cJSON *item = cJSON_GetObjectItemCaseSensitive(all, keys[i]);
        if (item && strcmp(keys[i], "batt_voltage")==0 && !cJSON_IsNumber(item)) {
            // The LILYGO has no validated onboard voltage ADC. Do not send N/A to a numeric HA sensor.
            cJSON_AddNullToObject(status, "batt_voltage");
        } else if (item) {
            cJSON *copy = cJSON_Duplicate(item, true);
            if (copy && !cJSON_AddItemToObject(status, keys[i], copy))
                cJSON_Delete(copy);
        }
    }
    cJSON_Delete(all);
    const bool active = lilygo_autopid_active();
    cJSON_AddBoolToObject(status, "autopid_enabled", active);
    cJSON_AddStringToObject(status, "ecu_status", active && autopid_get_ecu_status() ? "online" : "offline");
    cJSON_AddNumberToObject(status, "uptime_sec", (double)(esp_timer_get_time() / 1000000));
    if (!cJSON_AddItemToObject(root, "status", status)) {
        cJSON_Delete(status);
        cJSON_Delete(root);
        return NULL;
    }
    // The installed HA WiCAN version creates numeric dynamic entities from
    // this envelope. This key is adapter telemetry, NOT a vehicle PID.
    // Send null rather than a made-up zero if the station sample is missing.
    cJSON *metrics = cJSON_CreateObject();
    cJSON *metadata = cJSON_CreateObject();
    cJSON *rssi_config = cJSON_CreateObject();
    if (!metrics || !metadata || !rssi_config) {
        cJSON_Delete(metrics);
        cJSON_Delete(metadata);
        cJSON_Delete(rssi_config);
        cJSON_Delete(root);
        return NULL;
    }
    const cJSON *rssi = cJSON_GetObjectItemCaseSensitive(status, "wifi_rssi");
    if (cJSON_IsNumber(rssi))
        cJSON_AddNumberToObject(metrics, "wifi_rssi", rssi->valuedouble);
    else
        cJSON_AddNullToObject(metrics, "wifi_rssi");
    cJSON_AddStringToObject(rssi_config, "unit", "dBm");
    cJSON_AddStringToObject(rssi_config, "class", "signal_strength");
    cJSON_AddItemToObject(metadata, "wifi_rssi", rssi_config);
    kangoo_soc_t observed=lilygo_soc_snapshot();
    {
#if defined(LILYGO_SOC_BENCH) && LILYGO_SOC_BENCH
        (void)observed;
        cJSON_AddNullToObject(metrics,"SOC");
#else
        if (kangoo_soc_fresh(&observed,esp_timer_get_time()))
            cJSON_AddNumberToObject(metrics,"SOC",(double)observed.hundredths/100);
        else
            cJSON_AddNullToObject(metrics,"SOC");
#endif
        cJSON *soc_config=cJSON_CreateObject();
        if (soc_config) {
            cJSON_AddStringToObject(soc_config,"unit","%");
            cJSON_AddStringToObject(soc_config,"class","battery");
            cJSON_AddItemToObject(metadata,"SOC",soc_config);
        }
    }
    if (active) {
        char *cfg_json = autopid_get_config();
        char *val_json = autopid_data_snapshot();
        cJSON *cfg = cfg_json ? cJSON_Parse(cfg_json) : NULL;
        cJSON *vals = val_json ? cJSON_Parse(val_json) : NULL;
        free(cfg_json);
        free(val_json);
        // Native AutoPID profile owns the vehicle keys in active mode.
        cJSON *item = NULL;
        cJSON_ArrayForEach(item, cfg) {
            if (!item->string || strcmp(item->string, "wifi_rssi") == 0) continue;
            cJSON_DeleteItemFromObjectCaseSensitive(metadata, item->string);
            cJSON_AddItemToObject(metadata, item->string, cJSON_Duplicate(item, true));
            const cJSON *val = cJSON_GetObjectItemCaseSensitive(vals, item->string);
            cJSON_DeleteItemFromObjectCaseSensitive(metrics, item->string);
            cJSON_AddItemToObject(metrics, item->string, val ? cJSON_Duplicate(val, true) : cJSON_CreateNull());
        }
        // Never substitute a passive/fixture sample for missing native SOC.
        if (!cJSON_GetObjectItemCaseSensitive(cfg, "SOC")) {
            cJSON_DeleteItemFromObjectCaseSensitive(metrics, "SOC");
            cJSON_AddNullToObject(metrics, "SOC");
        }
        cJSON_Delete(cfg);
        cJSON_Delete(vals);
    }
    cJSON_AddItemToObject(root, "config", metadata);
    cJSON_AddItemToObject(root, "autopid_data", metrics);
    char *body = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return body;
}

static esp_err_t post_status(const char *url, const char *body, int *http_status)
{
    *http_status = -1;
    const bool https = strncmp(url, "https://", 8) == 0;
    if (!https && strncmp(url, "http://", 7) != 0)
        return ESP_ERR_INVALID_ARG;
    esp_http_client_config_t config = {
        .url = url,
        .method = HTTP_METHOD_POST,
        .timeout_ms = 5000,
        .disable_auto_redirect = true,
    };
    if (https) {
#if CONFIG_MBEDTLS_CERTIFICATE_BUNDLE
        // Never skip certificate or hostname validation. No HTTP downgrade.
        config.crt_bundle_attach = esp_crt_bundle_attach;
        static bool sntp_started;
        if (time(NULL) < 1700000000) {
            if (!sntp_started) {
                esp_sntp_config_t ntp = ESP_NETIF_SNTP_DEFAULT_CONFIG("pool.ntp.org");
                if (esp_netif_sntp_init(&ntp) == ESP_OK)
                    sntp_started = true;
            }
            return ESP_ERR_INVALID_STATE;
        }
#else
        return ESP_ERR_NOT_SUPPORTED;
#endif
    }
    esp_http_client_handle_t client = esp_http_client_init(&config);
    if (!client)
        return ESP_ERR_NO_MEM;
    esp_err_t result = esp_http_client_set_header(client, "Content-Type", "application/json");
    if (result == ESP_OK)
        result = esp_http_client_set_post_field(client, body, strlen(body));
    if (result == ESP_OK)
        result = esp_http_client_perform(client);
    if (result == ESP_OK)
        *http_status = esp_http_client_get_status_code(client);
    esp_http_client_cleanup(client);
    return result;
}

static void status_webhook_task(void *arg)
{
    (void)arg;
    int64_t last_post = -1;
    for (;;) {
        ha_webhook_config_t cfg = {0};
        if (config_server_get_webhook_en() && wifi_network_is_connected() &&
            ha_webhooks_get_config(&cfg) == ESP_OK && cfg.enabled && cfg.url[0]) {
            int interval = cfg.interval > 0 ? cfg.interval : 15;
            if (interval > 3600) interval = 3600;
            int64_t now = esp_timer_get_time();
            if (last_post < 0 || now - last_post >= (int64_t)interval * 1000000) {
                last_post = now;
                char *body = make_body();
                int code = -1;
                esp_err_t err = body ? post_status(cfg.url, body, &code) : ESP_ERR_NO_MEM;
                free(body);
                // Keep a registration changed during the network operation intact.
                ha_webhook_config_t current = {0};
                if (ha_webhooks_get_config(&current) == ESP_OK &&
                    current.enabled == cfg.enabled && current.interval == cfg.interval &&
                    strcmp(current.url, cfg.url) == 0) {
                    if (err == ESP_OK && code >= 200 && code < 300) {
                        ++current.success_count;
                        current.retries = 0;
                        strlcpy(current.status, "ok", sizeof(current.status));
                        utc_now(current.last_post, sizeof(current.last_post));
                        current.last_error[0] = current.last_error_time[0] = '\0';
                    } else {
                        ++current.fail_count;
                        ++current.retries;
                        strlcpy(current.status, "failed", sizeof(current.status));
                        utc_now(current.last_error_time, sizeof(current.last_error_time));
                        snprintf(current.last_error, sizeof(current.last_error),
                                 "%s; HTTP %d", esp_err_to_name(err), code);
                    }
                    (void)ha_webhooks_update_runtime_if_current(&current);
                }
            }
        }
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

void lilygo_webhook_start(void)
{
    if (xTaskCreate(status_webhook_task, "lilygo_ha", 7168, NULL, 3, NULL) != pdPASS)
        ESP_LOGE("LILYGO_HA", "Cannot start status webhook task");
}
