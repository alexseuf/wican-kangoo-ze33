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
#include "lilygo_heap_diag.h"
#include "esp_system.h"
#include "esp_heap_caps.h"
bool lilygo_autopid_active(void);
kangoo_soc_t lilygo_soc_snapshot(void);
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

// Static bounded diagnostics. Sampling cannot capture every allocation.
// Lifetime low-water is cumulative, not attributable to a stage by itself.
static portMUX_TYPE heap_lock=portMUX_INITIALIZER_UNLOCKED;
typedef struct {uint32_t count,free_min,largest_min,lifetime_min_last;} heap_sample_t;
static heap_sample_t samples[LILYGO_HEAP_COUNT];
void lilygo_heap_sample(lilygo_heap_stage_t stage) {
    if((unsigned)stage>=LILYGO_HEAP_COUNT) return;
    uint32_t f=esp_get_free_heap_size();
    uint32_t l=heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);
    uint32_t m=esp_get_minimum_free_heap_size();
    portENTER_CRITICAL(&heap_lock);
    heap_sample_t *s=&samples[stage];
    if(!s->count || f<s->free_min) s->free_min=f;
    if(!s->count || l<s->largest_min) s->largest_min=l;
    ++s->count; s->lifetime_min_last=m;
    portEXIT_CRITICAL(&heap_lock);
}
void lilygo_heap_json(cJSON *root) {
    static const char *names[]={"profile_begin","profile_buffer","profile_parsed","profile_end",
        "lbc_begin","lbc_response","lbc_decoded","webhook_begin","webhook_config",
        "webhook_values","webhook_body","webhook_end","ota_begin","ota_event","ota_end"};
    heap_sample_t copy[LILYGO_HEAP_COUNT];
    portENTER_CRITICAL(&heap_lock);
    memcpy(copy,samples,sizeof(copy));
    portEXIT_CRITICAL(&heap_lock);
    cJSON *o=cJSON_AddObjectToObject(root,"heap_diagnostics");
    if(!o) return;
    for(unsigned i=0;i<LILYGO_HEAP_COUNT;i++){
        if(!copy[i].count) continue;
        cJSON *g=cJSON_AddObjectToObject(o,names[i]);
        if(!g) continue;
        cJSON_AddNumberToObject(g,"samples",copy[i].count);
        cJSON_AddNumberToObject(g,"free_min_sampled",copy[i].free_min);
        cJSON_AddNumberToObject(g,"largest_internal_min_sampled",copy[i].largest_min);
        cJSON_AddNumberToObject(g,"lifetime_min_last",copy[i].lifetime_min_last);
    }
}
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
        cJSON *cfg = cfg_json ? cJSON_Parse(cfg_json) : NULL;
        free(cfg_json);
        lilygo_heap_sample(LILYGO_HEAP_WEBHOOK_CONFIG);
        char *val_json = autopid_data_snapshot();
        cJSON *vals = val_json ? cJSON_Parse(val_json) : NULL;
        free(val_json);
        lilygo_heap_sample(LILYGO_HEAP_WEBHOOK_VALUES);
        if (!cJSON_IsObject(cfg) || !cJSON_IsObject(vals)) {
            cJSON_Delete(cfg); cJSON_Delete(vals);
            cJSON_Delete(metadata); cJSON_Delete(metrics); cJSON_Delete(root);
            return NULL;
        }
        // Move nodes instead of duplicating entire metadata/value trees.
        // Transfer one node at a time; the remaining tree retains ownership.
        bool ok=true, native_soc=false;
        while (cfg->child && ok) {
            cJSON *item=cJSON_DetachItemViaPointer(cfg,cfg->child);
            if(!item->string || !strcmp(item->string,"wifi_rssi")) {
                cJSON_Delete(item);
                continue;
            }
            const char *key=item->string;
            if(!strcmp(key,"SOC")) native_soc=true;
            cJSON *val=cJSON_DetachItemFromObjectCaseSensitive(vals,key);
            if(!val) val=cJSON_CreateNull();
            cJSON_DeleteItemFromObjectCaseSensitive(metadata,key);
            cJSON_DeleteItemFromObjectCaseSensitive(metrics,key);
            // cJSON_AddItemToObject duplicates the key before freeing the
            // old item->string. Add the value first while key is still valid.
            if(!val || !cJSON_AddItemToObject(metrics,key,val)) {
                cJSON_Delete(val); cJSON_Delete(item); ok=false; break;
            }
            if(!cJSON_AddItemToObject(metadata,key,item)) {
                cJSON_Delete(item); ok=false; break;
            }
        }
        if(ok && !native_soc) {
            cJSON_DeleteItemFromObjectCaseSensitive(metrics,"SOC");
            ok=cJSON_AddNullToObject(metrics,"SOC")!=NULL;
        }
        cJSON_Delete(cfg);
        cJSON_Delete(vals);
        if(!ok) {
            cJSON_Delete(metadata); cJSON_Delete(metrics); cJSON_Delete(root);
            return NULL;
        }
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

extern bool lilygo_maintenance_requested(void);

static void status_webhook_task(void *arg)
{
    (void)arg;
    int64_t last_post = -1;
    for (;;) {
        ha_webhook_config_t cfg = {0};
        if (!lilygo_maintenance_requested() &&
            config_server_get_webhook_en() && wifi_network_is_connected() &&
            ha_webhooks_get_config(&cfg) == ESP_OK && cfg.enabled && cfg.url[0]) {
            int interval = cfg.interval > 0 ? cfg.interval : 15;
            if (interval > 3600) interval = 3600;
            int64_t now = esp_timer_get_time();
            if (last_post < 0 || now - last_post >= (int64_t)interval * 1000000) {
                last_post = now;
                lilygo_heap_sample(LILYGO_HEAP_WEBHOOK_BEGIN);
                char *body = make_body();
                lilygo_heap_sample(LILYGO_HEAP_WEBHOOK_BODY);
                int code = -1;
                esp_err_t err = body ? post_status(cfg.url, body, &code) : ESP_ERR_NO_MEM;
                free(body);
                lilygo_heap_sample(LILYGO_HEAP_WEBHOOK_END);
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
