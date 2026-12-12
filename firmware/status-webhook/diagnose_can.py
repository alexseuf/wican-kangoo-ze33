#!/usr/bin/env python3
"""Native WiCAN diagnostics with cumulative pre-request counters separated from live faults."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
overlay = Path(__file__).resolve().parent

def edit(path, old, new):
    p = root / path
    s = p.read_text()
    if s.count(old) != 1:
        raise SystemExit(f"Unexpected anchor count {path}: {s.count(old)} for {old[:100]!r}")
    p.write_text(s.replace(old, new, 1))

shutil.copyfile(overlay / "lilygo_can_diag.h", root / "main/lilygo_can_diag.h")
for path in ("main/can.c", "main/autopid.c", "main/elm327.c", "main/config_server.c"):
    edit(path, '#include "freertos/FreeRTOS.h"', '#include "freertos/FreeRTOS.h"\n#include "lilygo_can_diag.h"')

edit("main/can.c", "static bool lilygo_tx_fault;", """static bool lilygo_tx_fault;
static portMUX_TYPE diag_lock = portMUX_INITIALIZER_UNLOCKED;
static bool baseline_valid;
static uint32_t baseline_bus_errors, baseline_rx_missed, baseline_rx_overrun;
#define LILYGO_RX_QUEUE_LEN 256
static uint32_t request_rx_missed;
static bool request_started;
static struct {
    uint32_t attempts, queued, rejected, rx_frames;
    uint32_t last_id, pid_attempts, responses;
    esp_err_t last_error;
    const char *reason, *stage, *response;
    bool fault_latched;
    twai_status_info_t fault_status;
} diag = {.reason = "not_attempted", .stage = "not_started",
          .response = "not_attempted"};

void lilygo_diag_stage(const char *stage)
{
    portENTER_CRITICAL(&diag_lock);
    diag.stage = stage;
    if (strcmp(stage, "pid_attempt") == 0) ++diag.pid_attempts;
    portEXIT_CRITICAL(&diag_lock);
}
void lilygo_diag_response(const char *response)
{
    portENTER_CRITICAL(&diag_lock);
    diag.response = response;
    if (strcmp(response, "matching_can_response") == 0) ++diag.responses;
    portEXIT_CRITICAL(&diag_lock);
}
static esp_err_t diag_send_result(esp_err_t err, const char *reason)
{
    portENTER_CRITICAL(&diag_lock);
    diag.last_error = err;
    diag.reason = reason;
    if (err == ESP_OK) ++diag.queued;
    else ++diag.rejected;
    portEXIT_CRITICAL(&diag_lock);
    if (err != ESP_OK)
        ESP_LOGW("LILYGO_CAN", "TX rejected: %s (%s)", reason, esp_err_to_name(err));
    return err;
}""")

# Change only the LILYGO software RX queue size, not native TWAI timing/TX queue.
for cfg in ("g_config_silent", "g_config_normal"):
    old = f"ESP_ERROR_CHECK(twai_driver_install(&{cfg}, (const twai_timing_config_t *)t_config, &f_config));"
    edit("main/can.c", old, f"""#if HARDWARE_VER == WICAN_LILYGO
        twai_general_config_t local_cfg = {cfg};
        local_cfg.rx_queue_len = LILYGO_RX_QUEUE_LEN;
        ESP_ERROR_CHECK(twai_driver_install(&local_cfg, (const twai_timing_config_t *)t_config, &f_config));
#else
        {old}
#endif""")

# Keep the read-only gate and physical fault checks.
edit("main/can.c", """    if (!message || !lilygo_autopid_owner ||
        xTaskGetCurrentTaskHandle() != lilygo_autopid_owner ||
        config_server_protocol() != AUTO_PID ||
        config_server_get_can_mode() != CAN_NORMAL ||
        can_cfg.silent || lilygo_tx_fault ||
        message->extd || message->rtr || message->identifier != 0x7E4 ||
        message->data_length_code != 8 ||
        !((message->data[0] == 3 && message->data[1] == 0x22) ||
          message->data[0] == 0x30))
        return ESP_ERR_NOT_SUPPORTED;""", """    portENTER_CRITICAL(&diag_lock);
    ++diag.attempts;
    diag.last_id = message ? message->identifier : 0;
    portEXIT_CRITICAL(&diag_lock);
    if (!message)
        return diag_send_result(ESP_ERR_NOT_SUPPORTED, "null_message");
    if (!lilygo_autopid_owner ||
        xTaskGetCurrentTaskHandle() != lilygo_autopid_owner)
        return diag_send_result(ESP_ERR_NOT_SUPPORTED, "not_autopid_owner");
    if (config_server_protocol() != AUTO_PID ||
        config_server_get_can_mode() != CAN_NORMAL || can_cfg.silent)
        return diag_send_result(ESP_ERR_NOT_SUPPORTED, "not_active_normal_mode");
    if (lilygo_tx_fault)
        return diag_send_result(ESP_ERR_NOT_SUPPORTED, "fault_latched");
    if (message->extd || message->rtr || message->identifier != 0x7E4 ||
        message->data_length_code != 8 ||
        !((message->data[0] == 3 && message->data[1] == 0x22) ||
          message->data[0] == 0x30))
        return diag_send_result(ESP_ERR_NOT_SUPPORTED, "frame_not_allowlisted");""")

edit("main/can.c", """    if (twai_get_status_info(&status) != ESP_OK ||
        status.state != TWAI_STATE_RUNNING || status.bus_error_count ||
        status.tx_failed_count || status.tx_error_counter ||
        status.rx_error_counter || status.rx_missed_count ||
        status.rx_overrun_count) {
        lilygo_tx_fault = true;
        return ESP_ERR_INVALID_STATE;
    }""", """    esp_err_t status_err = twai_get_status_info(&status);
    // Cumulative counters may contain events from before the first request.
    // Preserve native TWAI bus-off handling and reject live errors, failed
    // transmissions and physical errors. RX queue misses between requests
    // do not indicate a physical bus fault.
    if (!baseline_valid && status_err == ESP_OK &&
        status.state == TWAI_STATE_RUNNING && !status.tx_failed_count &&
        !status.tx_error_counter && !status.rx_error_counter) {
        portENTER_CRITICAL(&diag_lock);
        baseline_bus_errors = status.bus_error_count;
        baseline_rx_missed = status.rx_missed_count;
        baseline_rx_overrun = status.rx_overrun_count;
        baseline_valid = true;
        portEXIT_CRITICAL(&diag_lock);
    }
    const bool new_bus_error = status.bus_error_count != baseline_bus_errors;
    const bool new_rx_overrun = status.rx_overrun_count != baseline_rx_overrun;
    if (status_err != ESP_OK ||
        status.state != TWAI_STATE_RUNNING || new_bus_error ||
        status.tx_failed_count || status.tx_error_counter ||
        status.rx_error_counter || new_rx_overrun) {
        lilygo_tx_fault = true;
        portENTER_CRITICAL(&diag_lock);
        diag.fault_latched = true;
        diag.fault_status = status;
        portEXIT_CRITICAL(&diag_lock);
        return diag_send_result(ESP_ERR_INVALID_STATE,
            status_err != ESP_OK ? "twai_status_unavailable" :
            status.state != TWAI_STATE_RUNNING ? "twai_not_running" :
            new_bus_error ? "new_bus_error" :
            status.tx_failed_count ? "tx_failed_count" :
            status.tx_error_counter ? "tx_error_counter" :
            status.rx_error_counter ? "rx_error_counter" :
            "new_rx_overrun");
    }
    if (message->data[0] == 3) {
        request_rx_missed = status.rx_missed_count;
        request_started = true;
    } else if (!request_started || status.rx_missed_count != request_rx_missed) {
        return diag_send_result(ESP_ERR_INVALID_STATE, "rx_loss_during_response");
    }""")
edit("main/can.c", """		return twai_transmit(message, ticks_to_wait);
	}
	else return ESP_ERR_INVALID_STATE;""", """#if HARDWARE_VER == WICAN_LILYGO
        esp_err_t err = twai_transmit(message, ticks_to_wait);
        return diag_send_result(err, err == ESP_OK ? "accepted_by_driver" : "twai_transmit_failed");
#else
		return twai_transmit(message, ticks_to_wait);
#endif
	}
#if HARDWARE_VER == WICAN_LILYGO
    return diag_send_result(ESP_ERR_INVALID_STATE, "can_enable_bit_clear");
#else
	else return ESP_ERR_INVALID_STATE;
#endif""")
edit("main/can.c", "		return twai_receive(message, ticks_to_wait);", """        esp_err_t result = twai_receive(message, ticks_to_wait);
#if HARDWARE_VER == WICAN_LILYGO
        if (result == ESP_OK) {
            portENTER_CRITICAL(&diag_lock);
            ++diag.rx_frames;
            portEXIT_CRITICAL(&diag_lock);
        }
#endif
        return result;""")
p = root / "main/can.c"
p.write_text(p.read_text() + """
#if HARDWARE_VER == WICAN_LILYGO
// Reject incomplete response windows without changing native decoding.
bool lilygo_diag_request_ok(void)
{
    twai_status_info_t s = {0};
    esp_err_t err = twai_get_status_info(&s);
    bool physical_fault = err != ESP_OK || s.state != TWAI_STATE_RUNNING ||
        s.bus_error_count != baseline_bus_errors || s.tx_failed_count ||
        s.tx_error_counter || s.rx_error_counter ||
        s.rx_overrun_count != baseline_rx_overrun;
    bool ok = request_started && !lilygo_tx_fault && !physical_fault &&
        s.rx_missed_count == request_rx_missed;
    request_started = false;
    if (physical_fault && !lilygo_tx_fault) {
        lilygo_tx_fault = true;
        portENTER_CRITICAL(&diag_lock);
        diag.fault_latched = true;
        diag.fault_status = s;
        portEXIT_CRITICAL(&diag_lock);
    }
    return ok;
}
static void diag_status_fields(cJSON *o, const twai_status_info_t *s)
{
    cJSON_AddNumberToObject(o, "state", s->state);
    cJSON_AddNumberToObject(o, "tx_error_counter", s->tx_error_counter);
    cJSON_AddNumberToObject(o, "rx_error_counter", s->rx_error_counter);
    cJSON_AddNumberToObject(o, "tx_failed_count", s->tx_failed_count);
    cJSON_AddNumberToObject(o, "rx_missed_count", s->rx_missed_count);
    cJSON_AddNumberToObject(o, "rx_overrun_count", s->rx_overrun_count);
    cJSON_AddNumberToObject(o, "arb_lost_count", s->arb_lost_count);
    cJSON_AddNumberToObject(o, "bus_error_count", s->bus_error_count);
    cJSON_AddNumberToObject(o, "msgs_to_tx", s->msgs_to_tx);
    cJSON_AddNumberToObject(o, "msgs_to_rx", s->msgs_to_rx);
}

void lilygo_diag_json(cJSON *root)
{
    __typeof__(diag) copy;
    bool base_valid;
    uint32_t base_bus, base_missed, base_overrun;
    portENTER_CRITICAL(&diag_lock);
    copy = diag;
    base_valid = baseline_valid;
    base_bus = baseline_bus_errors;
    base_missed = baseline_rx_missed;
    base_overrun = baseline_rx_overrun;
    portEXIT_CRITICAL(&diag_lock);
    cJSON *o = cJSON_AddObjectToObject(root, "can_diagnostics");
    if (!o) return;
    cJSON_AddNumberToObject(o, "tx_attempts", copy.attempts);
    cJSON_AddNumberToObject(o, "tx_accepted_by_driver", copy.queued);
    cJSON_AddNumberToObject(o, "tx_rejected", copy.rejected);
    cJSON_AddNumberToObject(o, "rx_frames_since_boot", copy.rx_frames);
    cJSON_AddNumberToObject(o, "last_tx_id", copy.last_id);
    cJSON_AddStringToObject(o, "last_tx_error", esp_err_to_name(copy.last_error));
    cJSON_AddStringToObject(o, "last_tx_reason", copy.reason);
    cJSON_AddStringToObject(o, "autopid_stage", copy.stage);
    cJSON_AddNumberToObject(o, "pid_attempts", copy.pid_attempts);
    cJSON_AddStringToObject(o, "last_response", copy.response);
    cJSON_AddNumberToObject(o, "matching_can_responses", copy.responses);
    cJSON_AddNumberToObject(o, "rx_queue_len", LILYGO_RX_QUEUE_LEN);
    cJSON_AddBoolToObject(o, "fault_latched", copy.fault_latched);
    cJSON_AddBoolToObject(o, "baseline_valid", base_valid);
    if (base_valid) {
        cJSON *base = cJSON_AddObjectToObject(o, "pre_request_baseline");
        if (base) {
            cJSON_AddNumberToObject(base, "bus_error_count", base_bus);
            cJSON_AddNumberToObject(base, "rx_missed_count", base_missed);
            cJSON_AddNumberToObject(base, "rx_overrun_count", base_overrun);
        }
    }
    twai_status_info_t s = {0};
    esp_err_t err = twai_get_status_info(&s);
    cJSON_AddStringToObject(o, "twai_status_result", esp_err_to_name(err));
    if (err == ESP_OK) {
        cJSON *current = cJSON_AddObjectToObject(o, "twai");
        if (current) diag_status_fields(current, &s);
    }
    if (copy.fault_latched) {
        cJSON *fault = cJSON_AddObjectToObject(o, "first_fault");
        if (fault) diag_status_fields(fault, &copy.fault_status);
    }
}
#endif
""")

# Native ELM327 should not wait for a response when the driver rejected TX.
edit("main/elm327.c", """	can_flush_rx();
	can_send(&txframe, 1);
	xEventGroupSetBits(elm327_event_group, ELM327_READY_TO_RECEIVE_CAN);""", """	can_flush_rx();
#if HARDWARE_VER == WICAN_LILYGO
    esp_err_t tx_result = can_send(&txframe, 1);
    if (tx_result != ESP_OK) {
        lilygo_diag_response("tx_rejected");
        ESP_LOGW(TAG, "CAN send rejected: %s", esp_err_to_name(tx_result));
        strcat(rsp, "CAN ERROR\\r\\r>");
        elm327_response(rsp, 0, queue);
        return 0;
    }
    lilygo_diag_response("waiting_for_response");
#else
	can_send(&txframe, 1);
#endif
	xEventGroupSetBits(elm327_event_group, ELM327_READY_TO_RECEIVE_CAN);""")
edit("main/elm327.c", """	if(rsp_found == 0)
	{
		strcat((char*)rsp, "NO DATA\\r\\r>");""", """#if HARDWARE_VER == WICAN_LILYGO
    if (!lilygo_diag_request_ok()) {
        lilygo_diag_response("response_invalid_can_health_or_rx_loss");
        strcat(rsp, "CAN ERROR\\r\\r>");
        elm327_response(rsp, 0, queue);
        return 0;
    }
    lilygo_diag_response(rsp_found ? "matching_can_response" : "response_timeout");
#endif
	if(rsp_found == 0)
	{
		strcat((char*)rsp, "NO DATA\\r\\r>");""")

edit("main/autopid.c", "    send_commands(default_init, 50);", """#if HARDWARE_VER == WICAN_LILYGO
    lilygo_diag_stage("initializing");
#endif
    send_commands(default_init, 50);
#if HARDWARE_VER == WICAN_LILYGO
    lilygo_diag_stage("waiting_for_mqtt");
#endif""")
edit("main/autopid.c", '    ESP_LOGI(TAG, "Autopid Start loop");', '''#if HARDWARE_VER == WICAN_LILYGO
    lilygo_diag_stage("poll_loop");
#endif
    ESP_LOGI(TAG, "Autopid Start loop");''')
edit("main/autopid.c", '                        ESP_LOGI(TAG, "Executing command: %s", curr_pid->cmd);', '''#if HARDWARE_VER == WICAN_LILYGO
                        lilygo_diag_stage("pid_attempt");
#endif
                        ESP_LOGI(TAG, "Executing command: %s", curr_pid->cmd);''')
edit("main/autopid.c", "                                                param->value = result;", """                                                param->value = result;
#if HARDWARE_VER == WICAN_LILYGO
                                                lilygo_diag_stage("value_decoded");
#endif""")
# Status-only endpoint: no implicit scan with polling disabled.
edit("main/config_server.c", "    char *data = autopid_data_read();", """#if HARDWARE_VER == WICAN_LILYGO
    char *data = autopid_data_snapshot();
#else
    char *data = autopid_data_read();
#endif""")
# Actual file length is already known; do not scan uninitialized heap memory.
edit("main/config_server.c", """    // Find the last closing brace and terminate the string there
    char *last_brace = strrchr(buf, '}');
    if (last_brace != NULL) {
        *(last_brace + 1) = '\\0';  // Terminate string right after the last }
        read_len = last_brace - buf + 1;  // Update length to new size
    }""", """    // fread returns the exact byte count; terminate before logging.
    buf[read_len] = '\\0';""")
edit("main/config_server.c", "	char *resp_str = cJSON_PrintUnformatted(root);", """#if HARDWARE_VER == WICAN_LILYGO
    lilygo_diag_json(root);
#endif
	char *resp_str = cJSON_PrintUnformatted(root);""")
# Do not leak credentials in diagnostic serial logs.
p = root / "main/config_server.c"
s = p.read_text()
import re
s, n = re.subn(r'^([ \t]*)ESP_LOG[IEWD]\(TAG, "(?:device_config\.(?:sta_pass|ap_pass|ble_pass|batt_alert_pass|batt_mqtt_pass|mqtt_pass)|config\.json): %s", [^;]+;', r'\1/* Credential-bearing log suppressed on LILYGO. */', s, flags=re.M)
if n != 7:
    raise SystemExit(f"Unexpected credential log count: {n}")
p.write_text(s)

# Prevent stale browser snapshots without modifying the original UI.
edit("main/config_server.c", """	httpd_resp_set_type(req, "application/json");
	httpd_resp_send(req, resp_str, HTTPD_RESP_USE_STRLEN);
	free(resp_str);
	return ESP_OK;""", """	httpd_resp_set_type(req, "application/json");
#if HARDWARE_VER == WICAN_LILYGO
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
#endif
	httpd_resp_send(req, resp_str, HTTPD_RESP_USE_STRLEN);
	free(resp_str);
	return ESP_OK;""")
