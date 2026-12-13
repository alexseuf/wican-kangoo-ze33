// SPDX-License-Identifier: GPL-3.0-only
// LILYGO integration of Espressif native HTTPS OTA. No custom flash writer.
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>
#include "kangoo_v011_profile.h"
#include "kangoo_v012_cells.h"
#include "kangoo_v020_counters.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_app_desc.h"
#include "esp_app_format.h"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_http_server.h"
#include "esp_https_ota.h"
#include "esp_ota_ops.h"
#include "esp_partition.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "esp_heap_caps.h"
#include "driver/twai.h"
#include "mbedtls/sha256.h"
#include "cJSON.h"
#include "config_server.h"
#include "lilygo_heap_diag.h"
#include "lilygo_runtime.h"
#define OTA_ROOT "https://raw.githubusercontent.com/alexseuf/wican-kangoo-ze33/ota-manifest/"
#define MANIFEST_URL OTA_ROOT "latest.json"
#define ASSET "wican-lilygo-ota.bin"
#define RECOVERY_VERSION "v0.17"
#define RECOVERY_SIZE 1331104
#define RECOVERY_SHA256 "7b5b52d4aef5c22e9ff019d65e2010c0c4a34fd739362b4be04fecc8c330445a"
#define OTA_LIMIT_US (300LL * 1000000)
typedef struct {
    char version[24];
    char sha[65];
    uint32_t size;
} release_t;
typedef struct {
    int http_status, redirects, tls_error, tls_flags, tls_api_result;
    uint32_t heap_before, heap_min_sampled, heap_after, largest_block_min;
    uint32_t received, expected;
    bool active;
} ota_diag_t;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static ota_diag_t diag;
static struct {
    release_t release;
    bool available, busy, server_ready, initialized;
    const char *phase;
    int progress;
    esp_err_t error;
} status = {.phase = "idle"};
static bool passive(void) {
    return lilygo_can_ota_stopped();
}
static esp_err_t prepare_maintenance(void) {
    return passive() ? ESP_OK : lilygo_can_ota_prepare();
}
static bool can_attempt_update(void) {
    return !lilygo_maintenance_requested() || passive();
}
static bool version_number(const char *v, uint32_t *out) {
    unsigned major, minor;
    int consumed = 0;
    char canonical[24];
    if (!v || strlen(v) >= sizeof(canonical) ||
        sscanf(v, "v%u.%u%n", &major, &minor, &consumed) != 2 ||
        v[consumed] != 0 || major > 9999 || minor > 99) return false;
    snprintf(canonical, sizeof(canonical), "v%u.%02u", major, minor);
    if (strcmp(canonical, v)) return false;
    *out = major * 100 + minor;
    return true;
}
static void set_phase(const char *phase, int progress, esp_err_t err, bool done) {
    portENTER_CRITICAL(&lock);
    status.phase = phase; status.progress = progress; status.error = err;
    if (done) status.busy = false;
    portEXIT_CRITICAL(&lock);
}
static void diag_start(uint32_t expected) {
    lilygo_heap_sample(LILYGO_HEAP_OTA_BEGIN);
    uint32_t heap = esp_get_free_heap_size();
    uint32_t largest = heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    portENTER_CRITICAL(&lock);
    diag = (ota_diag_t){.heap_before=heap, .heap_min_sampled=heap, .largest_block_min=largest,
                       .expected=expected, .active=true};
    portEXIT_CRITICAL(&lock);
}
static void diag_sample(void) {
    lilygo_heap_sample(LILYGO_HEAP_OTA_EVENT);
    uint32_t heap = esp_get_free_heap_size();
    uint32_t largest = heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    portENTER_CRITICAL(&lock);
    if (diag.active) {
        if (heap < diag.heap_min_sampled) diag.heap_min_sampled = heap;
        if (largest < diag.largest_block_min) diag.largest_block_min = largest;
    }
    portEXIT_CRITICAL(&lock);
}
static void diag_finish(void) {
    diag_sample();
    lilygo_heap_sample(LILYGO_HEAP_OTA_END);
    uint32_t heap = esp_get_free_heap_size();
    portENTER_CRITICAL(&lock);
    diag.heap_after = heap;
    diag.active = false;
    portEXIT_CRITICAL(&lock);
}
static void diag_bytes(uint32_t n) {
    portENTER_CRITICAL(&lock); diag.received = n; portEXIT_CRITICAL(&lock);
    diag_sample();
}
static void diag_http(esp_http_client_handle_t cl, bool tls, bool redirect) {
    int code = esp_http_client_get_status_code(cl);
    int err = 0, flags = 0;
    esp_err_t result = ESP_OK;
    if (tls) result = esp_http_client_get_and_clear_last_tls_error(cl, &err, &flags);
    portENTER_CRITICAL(&lock);
    if (code > 0) diag.http_status = code;
    if (redirect) diag.redirects++;
    if (tls && (err || flags || result != ESP_OK)) {
        diag.tls_error = err; diag.tls_flags = flags; diag.tls_api_result = result;
    }
    portEXIT_CRITICAL(&lock);
    diag_sample();
}
static esp_err_t ota_http_event(esp_http_client_event_t *e) {
    bool tls = e->event_id == HTTP_EVENT_ERROR || e->event_id == HTTP_EVENT_DISCONNECTED;
    bool redirect = e->event_id == HTTP_EVENT_ON_HEADER &&
        e->header_key && !strcasecmp(e->header_key, "Location");
    diag_http(e->client, tls, redirect);
    return ESP_OK;
}
typedef struct { char body[768]; size_t len; bool overflow; } manifest_buffer_t;
static esp_err_t manifest_event(esp_http_client_event_t *e) {
    ota_http_event(e);
    manifest_buffer_t *b = e->user_data;
    if (e->event_id == HTTP_EVENT_ON_DATA && esp_http_client_get_status_code(e->client) == 200) {
        if (e->data_len < 0 || (size_t)e->data_len >= sizeof(b->body) - b->len) {
            b->overflow = true;
            return ESP_FAIL;
        }
        memcpy(b->body + b->len, e->data, e->data_len);
        b->len += e->data_len; b->body[b->len] = 0;
        diag_bytes(b->len);
    }
    return ESP_OK;
}
static esp_err_t check_release(release_t *r) {
    manifest_buffer_t b = {0};
    esp_http_client_config_t cfg = {
        .url = MANIFEST_URL, .crt_bundle_attach = esp_crt_bundle_attach,
        .transport_type = HTTP_TRANSPORT_OVER_SSL, .timeout_ms = 15000,
        .max_redirection_count = 5, .event_handler = manifest_event, .user_data = &b,
        .buffer_size = 2048,
    };
    esp_http_client_handle_t cl = esp_http_client_init(&cfg);
    if (!cl) return ESP_ERR_NO_MEM;
    esp_err_t err = esp_http_client_perform(cl);
    int http = esp_http_client_get_status_code(cl);
    diag_http(cl, err != ESP_OK, false);
    int64_t expected = esp_http_client_get_content_length(cl);
    if (expected > 0 && expected <= UINT32_MAX) {
        portENTER_CRITICAL(&lock); diag.expected = (uint32_t)expected; portEXIT_CRITICAL(&lock);
    }
    esp_http_client_cleanup(cl);
    if (err != ESP_OK) return err;
    if (http == 404) return ESP_ERR_NOT_FOUND;
    if (http != 200 || b.overflow || !b.len) return ESP_ERR_INVALID_RESPONSE;
    cJSON *j = cJSON_ParseWithLengthOpts(b.body, b.len + 1, NULL, true);
    if (!j) return ESP_ERR_INVALID_RESPONSE;
    cJSON *ver = cJSON_GetObjectItemCaseSensitive(j, "version");
    cJSON *sha = cJSON_GetObjectItemCaseSensitive(j, "sha256");
    cJSON *size = cJSON_GetObjectItemCaseSensitive(j, "size");
    cJSON *target = cJSON_GetObjectItemCaseSensitive(j, "target");
    uint32_t number;
    const esp_partition_t *p = esp_ota_get_next_update_partition(NULL);
    err = ESP_ERR_INVALID_RESPONSE;
    if (p && cJSON_IsString(ver) && version_number(ver->valuestring, &number) &&
        cJSON_IsString(target) && !strcmp(target->valuestring, "wican-lilygo-esp32") &&
        cJSON_IsString(sha) && strlen(sha->valuestring) == 64 &&
        strspn(sha->valuestring, "0123456789abcdef") == 64 &&
        cJSON_IsNumber(size) && size->valuedouble >= 1024 &&
        size->valuedouble <= p->size &&
        size->valuedouble == (uint32_t)size->valuedouble) {
        snprintf(r->version, sizeof(r->version), "%s", ver->valuestring);
        memcpy(r->sha, sha->valuestring, 65);
        r->size = (uint32_t)size->valuedouble;
        err = ESP_OK;
    }
    cJSON_Delete(j);
    return err;
}
static bool newer(const release_t *r) {
    uint32_t running, candidate;
    return version_number(esp_app_get_description()->version, &running) &&
           version_number(r->version, &candidate) && candidate > running;
}
static esp_err_t verify_flash(const esp_partition_t *p, const release_t *r) {
    unsigned char buf[512], digest[32];
    mbedtls_sha256_context ctx;
    mbedtls_sha256_init(&ctx);
    esp_err_t err = ESP_FAIL;
    if (mbedtls_sha256_starts(&ctx, 0) != 0) goto done;
    for (size_t pos = 0; pos < r->size;) {
        size_t n = r->size - pos;
        if (n > sizeof(buf)) n = sizeof(buf);
        if (esp_partition_read(p, pos, buf, n) != ESP_OK ||
            mbedtls_sha256_update(&ctx, buf, n) != 0) goto done;
        pos += n;
        if (!(pos % 32768)) vTaskDelay(1);
    }
    if (mbedtls_sha256_finish(&ctx, digest) != 0) goto done;
    char hex[65];
    for (int i = 0; i < 32; ++i) snprintf(hex + i * 2, 3, "%02x", digest[i]);
    err = strcmp(hex, r->sha) ? ESP_ERR_INVALID_CRC : ESP_OK;
done:
    mbedtls_sha256_free(&ctx);
    return err;
}
// Only one installer can run. The SDK owns this client.
static esp_http_client_handle_t ota_http_client;
static esp_err_t remember_ota_http_client(esp_http_client_handle_t client) {
    ota_http_client = client;
    return ESP_OK;
}
static esp_err_t install_release(const release_t *r) {
    if (!passive() || !newer(r)) return ESP_ERR_INVALID_STATE;
    const esp_partition_t *p = esp_ota_get_next_update_partition(NULL);
    if (!p || r->size > p->size) return ESP_ERR_INVALID_SIZE;
    char url[192];
    snprintf(url, sizeof(url), OTA_ROOT "firmware/%s/" ASSET, r->version);
    esp_http_client_config_t http = {
        .url = url, .crt_bundle_attach = esp_crt_bundle_attach,
        .transport_type = HTTP_TRANSPORT_OVER_SSL, .timeout_ms = 15000,
        .max_redirection_count = 5, .buffer_size = 4096,
        .event_handler = ota_http_event,
    };
    esp_https_ota_config_t cfg = {
        .http_config = &http,
        .http_client_init_cb = remember_ota_http_client,
    };
    esp_https_ota_handle_t ota = NULL;
    int64_t deadline = esp_timer_get_time() + OTA_LIMIT_US;
    ota_http_client = NULL;
    esp_err_t err = esp_https_ota_begin(&cfg, &ota);
    esp_http_client_handle_t client = ota_http_client;
    ota_http_client = NULL;
    if (err != ESP_OK) return err;
    esp_app_desc_t desc = {0};
    err = esp_https_ota_get_img_desc(ota, &desc);
    if (err != ESP_OK) goto abort;
    if (strncmp(desc.project_name, "wican-fw_lilygo_", 16) ||
        strncmp(desc.version, r->version, sizeof(desc.version))) {
        err = ESP_ERR_INVALID_VERSION; goto abort;
    }
    do {
        if (!passive() || esp_timer_get_time() > deadline) {
            err = ESP_ERR_INVALID_STATE; goto abort;
        }
        err = esp_https_ota_perform(ota);
        int n = esp_https_ota_get_image_len_read(ota);
        if (n >= 0) diag_bytes((uint32_t)n);
        int percent = n > 0 ? (int)((uint64_t)n * 100 / r->size) : 0;
        set_phase("downloading", percent > 99 ? 99 : percent, ESP_OK, false);
        vTaskDelay(1);
    } while (err == ESP_ERR_HTTPS_OTA_IN_PROGRESS);
    if (err != ESP_OK) goto abort;
    if (!esp_https_ota_is_complete_data_received(ota) ||
        esp_https_ota_get_image_len_read(ota) != (int)r->size) {
        err = ESP_ERR_INVALID_SIZE; goto abort;
    }
    // The full body is in flash. Release TLS memory before hashing and validating.
    err = esp_http_client_close(client);
    if (err != ESP_OK) goto abort;
    set_phase("verifying", 99, ESP_OK, false);
    err = verify_flash(p, r);
    if (err != ESP_OK) goto abort;
    if (!passive()) { err = ESP_ERR_INVALID_STATE; goto abort; }
    // Espressif validates the image and changes boot selection only here.
    return esp_https_ota_finish(ota);
abort:
    esp_https_ota_abort(ota);
    return err;
}
// Local upload: raw application/octet-stream, based on Espressif's
// esp-iot-bridge web_server OTA receive/write loop and ESP-IDF app_update API.
// Keep memory bounded and always abort an unfinished native OTA transaction.
#define LOCAL_CHUNK 4096
#define LOCAL_HEADER_SIZE (sizeof(esp_image_header_t) + sizeof(esp_image_segment_header_t) + sizeof(esp_app_desc_t))
static esp_err_t local_receive(httpd_req_t *req, unsigned char *buf, size_t count, int64_t deadline) {
    size_t pos = 0;
    while (pos < count) {
        if (!passive()) return ESP_ERR_INVALID_STATE;
        if (esp_timer_get_time() >= deadline) return ESP_ERR_TIMEOUT;
        int n = httpd_req_recv(req, (char *)buf + pos, count - pos);
        if (n == HTTPD_SOCK_ERR_TIMEOUT) continue;
        if (n <= 0) return ESP_FAIL;
        pos += (size_t)n;
    }
    return ESP_OK;
}
static esp_err_t install_local(httpd_req_t *req, release_t *r, bool recovery) {
    esp_err_t err;
    esp_ota_handle_t ota = 0;
    bool opened = false;
    unsigned char *buf = malloc(LOCAL_CHUNK);
    unsigned char digest[32];
    mbedtls_sha256_context ctx;
    mbedtls_sha256_init(&ctx);
    if (!buf) { err = ESP_ERR_NO_MEM; goto done; }
    const esp_partition_t *p = esp_ota_get_next_update_partition(NULL);
    if (!p || req->content_len < LOCAL_HEADER_SIZE || req->content_len > p->size) {
        err = ESP_ERR_INVALID_SIZE; goto done;
    }
    r->size = req->content_len;
    int64_t deadline = esp_timer_get_time() + OTA_LIMIT_US;
    err = local_receive(req, buf, LOCAL_HEADER_SIZE, deadline);
    if (err != ESP_OK) goto done;
    esp_image_header_t hdr;
    esp_app_desc_t desc;
    memcpy(&hdr, buf, sizeof(hdr));
    memcpy(&desc, buf + sizeof(hdr) + sizeof(esp_image_segment_header_t), sizeof(desc));
    uint32_t candidate;
    if (hdr.magic != ESP_IMAGE_HEADER_MAGIC || hdr.chip_id != ESP_CHIP_ID_ESP32 ||
        desc.magic_word != ESP_APP_DESC_MAGIC_WORD ||
        !memchr(desc.version, 0, sizeof(desc.version)) ||
        strncmp(desc.project_name, "wican-fw_lilygo_", 16) ||
        !version_number(desc.version, &candidate)) {
        err = ESP_ERR_INVALID_VERSION; goto done;
    }
    // version_number has already checked the NUL and length. Format the
    // validated numeric version, avoiding an unbounded copy from image metadata.
    snprintf(r->version, sizeof(r->version), "v%u.%02u",
             (unsigned)(candidate / 100), (unsigned)(candidate % 100));
    if (recovery ? strcmp(r->version, RECOVERY_VERSION) != 0 : !newer(r)) {
        err = ESP_ERR_INVALID_VERSION;
        goto done;
    }
    // Image version and target checked before erasing the inactive slot.
    if (!passive()) { err = ESP_ERR_INVALID_STATE; goto done; }
    err = esp_ota_begin(p, r->size, &ota);
    if (err != ESP_OK) goto done;
    opened = true;
    if (mbedtls_sha256_starts(&ctx, 0) != 0) { err = ESP_FAIL; goto done; }
    size_t pos = 0, n = LOCAL_HEADER_SIZE;
    while (pos < r->size) {
        if (!passive()) { err = ESP_ERR_INVALID_STATE; goto done; }
        if (esp_timer_get_time() >= deadline) { err = ESP_ERR_TIMEOUT; goto done; }
        if (pos) {
            n = r->size - pos;
            if (n > LOCAL_CHUNK) n = LOCAL_CHUNK;
            err = local_receive(req, buf, n, deadline);
            if (err != ESP_OK) goto done;
        }
        if (mbedtls_sha256_update(&ctx, buf, n) != 0) { err = ESP_FAIL; goto done; }
        err = esp_ota_write(ota, buf, n);
        if (err != ESP_OK) goto done;
        pos += n;
        diag_bytes(pos);
        int pct = (int)((uint64_t)pos * 100 / r->size);
        set_phase("uploading", pct > 99 ? 99 : pct, ESP_OK, false);
        vTaskDelay(1);
    }
    if (mbedtls_sha256_finish(&ctx, digest) != 0) { err = ESP_FAIL; goto done; }
    char hex[65];
    for (int i = 0; i < 32; ++i) snprintf(hex + i * 2, 3, "%02x", digest[i]);
    if (strcmp(hex, r->sha)) { err = ESP_ERR_INVALID_CRC; goto done; }
    set_phase("verifying", 99, ESP_OK, false);
    // esp_ota_end consumes the handle, even on image validation failure.
    err = esp_ota_end(ota);
    opened = false;
    if (err != ESP_OK) goto done;
    err = verify_flash(p, r);
    if (err != ESP_OK) goto done;
    if (!passive()) { err = ESP_ERR_INVALID_STATE; goto done; }
    err = esp_ota_set_boot_partition(p);
done:
    if (opened) esp_ota_abort(ota);
    mbedtls_sha256_free(&ctx);
    free(buf);
    return err;
}
static void local_reboot(void *arg) {
    (void)arg;
    vTaskDelay(pdMS_TO_TICKS(1500));
    esp_restart();
}
esp_err_t lilygo_ota_upload(httpd_req_t *req) {
    char header[8], mime[40], sha[65];
    if (httpd_req_get_hdr_value_str(req, "X-WiCAN-OTA", header, sizeof(header)) != ESP_OK ||
        strcmp(header, "1") ||
        httpd_req_get_hdr_value_str(req, "Content-Type", mime, sizeof(mime)) != ESP_OK ||
        strcmp(mime, "application/octet-stream") ||
        httpd_req_get_hdr_value_str(req, "X-Firmware-SHA256", sha, sizeof(sha)) != ESP_OK ||
        strlen(sha) != 64 || strspn(sha, "0123456789abcdef") != 64) {
        httpd_resp_set_hdr(req, "Connection", "close");
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Raw BIN and SHA256 required; disconnect OBD");
        return ESP_FAIL;
    }
    const esp_partition_t *p = esp_ota_get_next_update_partition(NULL);
    if (!p || req->content_len < LOCAL_HEADER_SIZE || req->content_len > p->size) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid firmware size");
        return ESP_FAIL;
    }
    char recovery_header[16];
    bool recovery = httpd_req_get_hdr_value_len(req, "X-WiCAN-Recovery") > 0;
    if (recovery && (httpd_req_get_hdr_value_str(req, "X-WiCAN-Recovery",
                     recovery_header, sizeof(recovery_header)) != ESP_OK ||
        strcmp(recovery_header, RECOVERY_VERSION) ||
        strcmp(esp_app_get_description()->version, "v0.18") ||
        req->content_len != RECOVERY_SIZE || strcmp(sha, RECOVERY_SHA256))) {
        httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Recovery requires the exact v0.17 release BIN");
        return ESP_FAIL;
    }
    bool can_attempt = can_attempt_update();
    portENTER_CRITICAL(&lock);
    bool allowed = status.initialized && !status.busy && can_attempt;
    if (allowed) {
        status.busy = true; status.phase = "uploading";
        status.progress = 0; status.error = ESP_OK;
    }
    portEXIT_CRITICAL(&lock);
    if (!allowed) {
        httpd_resp_set_status(req, "409 Conflict");
        httpd_resp_sendstr(req, "OTA busy or not ready");
        return ESP_FAIL;
    }
    release_t r = {0};
    memcpy(r.sha, sha, sizeof(r.sha));
    set_phase("quiescing_can",0,ESP_OK,false);
    esp_err_t err=prepare_maintenance();
    if(err==ESP_OK) {
        diag_start(req->content_len);
        err=install_local(req,&r,recovery);
        diag_finish();
    }
    if (err != ESP_OK) {
        set_phase("error", 0, err, true);
        httpd_resp_set_status(req, "400 Bad Request");
        httpd_resp_set_hdr(req, "Connection", "close");
        httpd_resp_sendstr(req, esp_err_to_name(err));
        return ESP_FAIL;
    }
    set_phase("rebooting", 100, ESP_OK, false);
    httpd_resp_set_type(req, "application/json");
    httpd_resp_sendstr(req, "{\"status\":\"rebooting\"}");
    if (xTaskCreate(local_reboot, "ota_reboot", 2048, NULL, 3, NULL) != pdPASS)
        esp_restart();
    return ESP_OK;
}
static void ota_task(void *arg) {
    bool install = arg != NULL;
    release_t r = {0};
    if (install) {
        portENTER_CRITICAL(&lock); r = status.release; portEXIT_CRITICAL(&lock);
        set_phase("quiescing_can",0,ESP_OK,false);
        esp_err_t err=prepare_maintenance();
        if(err==ESP_OK) {
            diag_start(r.size);
            err=install_release(&r);
            diag_finish();
        }
        if (err == ESP_OK) {
            set_phase("rebooting", 100, ESP_OK, false);
            vTaskDelay(pdMS_TO_TICKS(1500));
            esp_restart();
        } else set_phase("error", 0, err, true);
    } else {
        diag_start(0);
        esp_err_t err = check_release(&r);
        diag_finish();
        bool avail = err == ESP_OK && newer(&r);
        portENTER_CRITICAL(&lock);
        status.release = r; status.available = avail;
        portEXIT_CRITICAL(&lock);
        set_phase(err == ESP_OK ? (avail ? "update_available" : "up_to_date") :
                  err == ESP_ERR_NOT_FOUND ? "no_release" : "error", 0, err, true);
    }
    vTaskDelete(NULL);
}
static esp_err_t get_status(httpd_req_t *req) {
    __typeof__(status) s;
    ota_diag_t d;
    portENTER_CRITICAL(&lock); s = status; d = diag; portEXIT_CRITICAL(&lock);
    cJSON *j = cJSON_CreateObject();
    if (!j) return httpd_resp_send_500(req);
    cJSON_AddStringToObject(j, "current", esp_app_get_description()->version);
    cJSON_AddStringToObject(j, "latest", s.release.version);
    cJSON_AddStringToObject(j, "phase", s.phase);
    cJSON_AddNumberToObject(j, "progress", s.progress);
    cJSON_AddBoolToObject(j, "busy", s.busy);
    cJSON_AddBoolToObject(j, "initialized", s.initialized);
    cJSON_AddBoolToObject(j, "available", s.available);
    cJSON_AddBoolToObject(j, "passive", passive() || (!lilygo_maintenance_requested() &&
        config_server_get_can_mode()==CAN_SILENT && config_server_protocol()==SLCAN));
    cJSON_AddBoolToObject(j,"maintenance_requested",lilygo_maintenance_requested());
    cJSON_AddBoolToObject(j,"can_attempt_update",can_attempt_update());
    cJSON_AddBoolToObject(j,"controller_stopped",passive());
    cJSON_AddBoolToObject(j,"transceiver_isolation_verified",false);
    cJSON_AddBoolToObject(j,"requires_obd_disconnect",true);
    cJSON_AddStringToObject(j, "error", esp_err_to_name(s.error));
    cJSON_AddNumberToObject(j, "free_heap", esp_get_free_heap_size());
    cJSON_AddNumberToObject(j, "min_heap", esp_get_minimum_free_heap_size());
    cJSON_AddNumberToObject(j, "largest_internal_block",
        heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    const esp_partition_t *running = esp_ota_get_running_partition();
    const esp_partition_t *boot = esp_ota_get_boot_partition();
    esp_ota_img_states_t state;
    if (running) {
        cJSON_AddStringToObject(j, "running_slot", running->label);
        if (esp_ota_get_state_partition(running, &state) == ESP_OK)
            cJSON_AddNumberToObject(j, "running_state", state);
    }
    if (boot) cJSON_AddStringToObject(j, "boot_slot", boot->label);
    cJSON_AddNumberToObject(j, "reset_reason", esp_reset_reason());
    cJSON *dj = cJSON_AddObjectToObject(j, "ota_diagnostics");
    if (dj) {
        cJSON_AddNumberToObject(dj, "http_status", d.http_status);
        cJSON_AddNumberToObject(dj, "redirects", d.redirects);
        cJSON_AddNumberToObject(dj, "tls_error", d.tls_error);
        cJSON_AddNumberToObject(dj, "tls_verify_flags", d.tls_flags);
        cJSON_AddNumberToObject(dj, "tls_api_result", d.tls_api_result);
        cJSON_AddNumberToObject(dj, "heap_before", d.heap_before);
        cJSON_AddNumberToObject(dj, "heap_min_sampled", d.heap_min_sampled);
        cJSON_AddNumberToObject(dj, "heap_after", d.heap_after);
        cJSON_AddNumberToObject(dj, "largest_block_min_sampled", d.largest_block_min);
        cJSON_AddNumberToObject(dj, "received_bytes", d.received);
        cJSON_AddNumberToObject(dj, "expected_bytes", d.expected);
        cJSON_AddBoolToObject(dj, "active", d.active);
    }
    char *body = cJSON_PrintUnformatted(j); cJSON_Delete(j);
    if (!body) return httpd_resp_send_500(req);
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    esp_err_t err = httpd_resp_sendstr(req, body); free(body);
    return err;
}
static esp_err_t post_action(httpd_req_t *req) {
    char header[8], query[48];
    if (req->content_len != 0 ||
        httpd_req_get_hdr_value_str(req, "X-WiCAN-OTA", header, sizeof(header)) != ESP_OK ||
        strcmp(header, "1") ||
        httpd_req_get_url_query_str(req, query, sizeof(query)) != ESP_OK)
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid OTA action");
    bool install = !strncmp(query, "install=", 8);
    if (!install && strcmp(query, "check"))
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid OTA action");
    bool can_attempt = can_attempt_update();
    portENTER_CRITICAL(&lock);
    bool allowed = status.initialized && !status.busy && can_attempt && (!install ||
        (status.available && !strcmp(query + 8, status.release.version)));
    if (allowed) {
        status.busy = true; status.phase = install ? "starting" : "checking";
        status.progress = 0; status.error = ESP_OK;
        if (!install) status.available = false;
    }
    portEXIT_CRITICAL(&lock);
    if (!allowed) {
        httpd_resp_set_status(req, "409 Conflict");
        return httpd_resp_sendstr(req, "OTA busy, not ready or version not checked");
    }
    if (xTaskCreate(ota_task, "github_ota", 10240, install ? (void *)1 : NULL, 3, NULL) != pdPASS) {
        set_phase("error", 0, ESP_ERR_NO_MEM, true);
        return httpd_resp_send_500(req);
    }
    return get_status(req);
}
static esp_err_t get_kangoo_profile(httpd_req_t *req) {
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Content-Disposition", "attachment; filename=kangoo-ze33-v011-car-data.json");
    return httpd_resp_sendstr(req, kangoo_v011_profile);
}
static esp_err_t get_kangoo_counters(httpd_req_t *req) {
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Content-Disposition", "attachment; filename=kangoo-ze33-v020-bms-counters.json");
    return httpd_resp_sendstr(req, kangoo_v020_counters);
}
static esp_err_t get_kangoo_cells(httpd_req_t *req) {
    httpd_resp_set_type(req, "application/json");
    httpd_resp_set_hdr(req, "Content-Disposition", "attachment; filename=kangoo-ze33-v012-cells.json");
    return httpd_resp_sendstr(req, kangoo_v012_cells);
}
void lilygo_ota_register(httpd_handle_t server) {
    const httpd_uri_t get = {.uri = "/firmware", .method = HTTP_GET, .handler = get_status};
    const httpd_uri_t post = {.uri = "/firmware", .method = HTTP_POST, .handler = post_action};
    const httpd_uri_t profile = {.uri = "/kangoo-profile.json", .method = HTTP_GET, .handler = get_kangoo_profile};
    const httpd_uri_t cells = {.uri = "/kangoo-cells.json", .method = HTTP_GET, .handler = get_kangoo_cells};
    const httpd_uri_t counters = {.uri = "/kangoo-counters.json", .method = HTTP_GET, .handler = get_kangoo_counters};
    bool ok = httpd_register_uri_handler(server, &get) == ESP_OK &&
              httpd_register_uri_handler(server, &post) == ESP_OK &&
              httpd_register_uri_handler(server, &profile) == ESP_OK &&
              httpd_register_uri_handler(server, &cells) == ESP_OK &&
              httpd_register_uri_handler(server, &counters) == ESP_OK;
    portENTER_CRITICAL(&lock); status.server_ready = ok; portEXIT_CRITICAL(&lock);
}
static void confirm_boot(void *arg) {
    (void)arg;
    // Do not validate simply because app_main was entered. No ECU response required.
    vTaskDelay(pdMS_TO_TICKS(20000));
    const esp_partition_t *p = esp_ota_get_running_partition();
    esp_ota_img_states_t state;
    bool pending = p && esp_ota_get_state_partition(p, &state) == ESP_OK &&
                   state == ESP_OTA_IMG_PENDING_VERIFY;
    bool healthy = false;
    for (int i = 0; i < 40; ++i) {
        twai_status_info_t can = {0};
        portENTER_CRITICAL(&lock); bool ready = status.server_ready; portEXIT_CRITICAL(&lock);
        if (ready && twai_get_status_info(&can) == ESP_OK && can.state == TWAI_STATE_RUNNING) {
            healthy = true; break;
        }
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
    if (pending && healthy && esp_ota_mark_app_valid_cancel_rollback() != ESP_OK)
        healthy = false;
    if (pending && !healthy && esp_ota_check_rollback_is_possible())
        esp_ota_mark_app_invalid_rollback_and_reboot();
    if(healthy) lilygo_runtime_boot_ready();
    portENTER_CRITICAL(&lock); status.initialized = healthy; portEXIT_CRITICAL(&lock);
    if (!healthy) set_phase("boot_health_failed", 0, ESP_ERR_INVALID_STATE, true);
    vTaskDelete(NULL);
}
void lilygo_ota_init(void) {
    if (xTaskCreate(confirm_boot, "ota_boot_check", 4096, NULL, 3, NULL) != pdPASS)
        set_phase("boot_health_failed", 0, ESP_ERR_NO_MEM, true);
}
