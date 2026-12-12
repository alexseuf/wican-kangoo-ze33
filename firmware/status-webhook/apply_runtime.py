#!/usr/bin/env python3
"""Preserve original AutoPID scheduler and add bounded commissioning + OTA software gate."""
from pathlib import Path
import shutil
import sys
root=Path(sys.argv[1])
overlay=Path(__file__).resolve().parent
for name in ("lilygo_runtime.h","lilygo_runtime_policy.h"):
    shutil.copyfile(overlay/name,root/"main"/name)
def edit(path,old,new):
    p=root/path
    s=p.read_text()
    if s.count(old)!=1:
        raise SystemExit(f"runtime anchor {path}: {s.count(old)} {old[:90]!r}")
    p.write_text(s.replace(old,new,1))
edit("main/can.c",'#include "kangoo_lbc.h"','#include "kangoo_lbc.h"\n#include "lilygo_runtime.h"\n#include "lilygo_runtime_policy.h"\n#include "esp_timer.h"\n#include <stdatomic.h>')
edit("main/can.c","static bool lilygo_tx_fault;",'''static bool lilygo_tx_fault;
static atomic_bool ota_quiesce=false, boot_ready=false;
static int64_t last_matching_us;
bool lilygo_maintenance_requested(void) {return atomic_load(&ota_quiesce);}
bool lilygo_runtime_ready(void) {return atomic_load(&boot_ready) && !atomic_load(&ota_quiesce);}
void lilygo_runtime_boot_ready(void) {atomic_store(&boot_ready,true);}
''')
edit("main/can.c",'    if (strcmp(response, "matching_can_response") == 0) ++diag.responses;','''    if (strcmp(response, "matching_can_response") == 0) {
        ++diag.responses;
        last_matching_us=esp_timer_get_time();
    }''')
edit("main/can.c","void can_enable(void)\n{","void can_enable(void)\n{\n    if(lilygo_maintenance_requested()) return;")
edit("main/can.c","void can_disable(void)\n{","void can_disable(void)\n{\n    if(lilygo_maintenance_requested()) return;")
edit("main/can.c","esp_err_t can_receive(twai_message_t *message, TickType_t ticks_to_wait)\n{","esp_err_t can_receive(twai_message_t *message, TickType_t ticks_to_wait)\n{\n    if(lilygo_maintenance_requested()) return ESP_ERR_INVALID_STATE;")
edit("main/can.c","    if (!message)\n        return diag_send_result",'''    if(!lilygo_runtime_ready()) return ESP_ERR_INVALID_STATE;
    if (!message)
        return diag_send_result''')
p=root/"main/can.c"
p.write_text(p.read_text()+'''
// Only existing native AutoPID task is permitted to transmit. Close its gate,
// acquire the existing ELM mutex (bounded), then stop the native controller.
// No GPIO polarity or transceiver isolation claims are made here.
extern bool lilygo_autopid_active(void);
extern bool lilygo_elm_try_lock(void);
extern void elm327_unlock(void);
bool lilygo_can_ota_stopped(void) {
    twai_status_info_t s={0};
    return lilygo_maintenance_requested() &&
           twai_get_status_info(&s)==ESP_OK && s.state==TWAI_STATE_STOPPED &&
           s.msgs_to_tx==0;
}
esp_err_t lilygo_can_ota_prepare(void) {
    atomic_store(&ota_quiesce,true);
    bool active=lilygo_autopid_active();
    if(active && !lilygo_elm_try_lock()) return ESP_ERR_TIMEOUT;
    twai_status_info_t s={0};
    esp_err_t err=twai_get_status_info(&s);
    if(err==ESP_OK && s.state==TWAI_STATE_RUNNING) err=twai_stop();
    if(err==ESP_OK && !lilygo_can_ota_stopped()) err=ESP_ERR_INVALID_STATE;
    if(active) elm327_unlock();
    return err;
}
bool lilygo_polling_healthy(int64_t start_us) {
    int64_t reply; bool fault;
    portENTER_CRITICAL(&diag_lock);
    reply=last_matching_us; fault=diag.fault_latched;
    portEXIT_CRITICAL(&diag_lock);
    return lilygo_runtime_ready() &&
        lilygo_session_valid(esp_timer_get_time(),start_us,reply,fault);
}
''')
edit("main/elm327.c","void elm327_lock(void)\n{",'''bool lilygo_elm_try_lock(void)
{
    return elm327_mutex && xSemaphoreTake(elm327_mutex,pdMS_TO_TICKS(5000))==pdTRUE;
}
void elm327_lock(void)
{''')
edit("main/autopid.c",'#include "lilygo_heap_diag.h"','#include "lilygo_heap_diag.h"\n#include "lilygo_runtime.h"\n#include "lilygo_runtime_policy.h"')
# No new remote start API. Explicitly selecting existing native polling in
# local UI opts into a bounded supervised commissioning window on next boot.
# The disabled configuration retains original single-scan behavior.
edit("main/autopid.c",'''    if(strcmp("enable", all_pids->autopid_polling) == 0)
    {''','''    const bool continuous_requested=strcmp("enable",all_pids->autopid_polling)==0;
    if(continuous_requested)
    {''')
edit("main/autopid.c",'''    while(1) 
    {
        static pid_type_t previous_pid_type = PID_MAX;

        dev_status_wait_for_bits(DEV_AWAKE_BIT, portMAX_DELAY);

        if (xEventGroupGetBits(xautopid_event_group) & AUTOPID_POLLING_DISABLED_BIT) 
        {
            xEventGroupWaitBits(xautopid_event_group, AUTOPID_REQUEST_BIT, pdFALSE, pdTRUE, portMAX_DELAY);
        }

        elm327_lock();''','''    int64_t session_start=0;
    bool session_finished=false;
    while(1)
    {
        static pid_type_t previous_pid_type = PID_MAX;
        dev_status_wait_for_bits(DEV_AWAKE_BIT, portMAX_DELAY);
        if(!lilygo_runtime_ready()) {
            vTaskDelay(pdMS_TO_TICKS(100));
            continue;
        }
        if(continuous_requested) {
            if(!session_start) {
                session_start=esp_timer_get_time();
                lilygo_polling_set("supervised_active",session_start);
            }
            if(session_finished || !lilygo_polling_healthy(session_start)) {
                if(!session_finished) lilygo_polling_set("supervised_stopped",session_start);
                session_finished=true;
                xEventGroupSetBits(xautopid_event_group,AUTOPID_POLLING_DISABLED_BIT);
                xEventGroupClearBits(xautopid_event_group,AUTOPID_REQUEST_BIT);
                vTaskDelay(pdMS_TO_TICKS(250));
                continue;
            }
        } else {
            lilygo_polling_set("single_scan",0);
            if(!(xEventGroupWaitBits(xautopid_event_group,AUTOPID_REQUEST_BIT,pdFALSE,pdTRUE,pdMS_TO_TICKS(250)) & AUTOPID_REQUEST_BIT))
                continue;
        }
        elm327_lock();''')
# At most one currently executing native transaction on exit. No new requests
# after the boundary, and maintenance gate also blocks native CAN TX.
edit("main/autopid.c",'''        // Loop through all PIDs
        for(uint32_t i = 0; i < all_pids->pid_count; i++) 
        {''','''        // Loop through all PIDs
        for(uint32_t i = 0; i < all_pids->pid_count; i++) 
        {
            if(!lilygo_runtime_ready() || (continuous_requested && !lilygo_polling_healthy(session_start))) break;''')
edit("main/autopid.c",'''                // Check parameter timer
                if(wc_timer_is_expired(&param->timer))''','''                if(!lilygo_runtime_ready() || (continuous_requested && !lilygo_polling_healthy(session_start))) break;
                // Check parameter timer
                if(wc_timer_is_expired(&param->timer))''')
# Use existing profile periods (10s/60s); no runtime or stored config rewrite.
edit("main/autopid.c","static void autopid_task(void *pvParameters)\n{",'''static portMUX_TYPE polling_lock=portMUX_INITIALIZER_UNLOCKED;
static const char *polling_state="not_started";
static int64_t polling_started;
static void lilygo_polling_set(const char *state,int64_t started) {
    portENTER_CRITICAL(&polling_lock);
    polling_state=state; polling_started=started;
    portEXIT_CRITICAL(&polling_lock);
}
void lilygo_polling_json(cJSON *root) {
    const char *state; int64_t started;
    portENTER_CRITICAL(&polling_lock);
    state=polling_state; started=polling_started;
    portEXIT_CRITICAL(&polling_lock);
    cJSON *o=cJSON_AddObjectToObject(root,"polling_diagnostics");
    if(!o) return;
    cJSON_AddStringToObject(o,"state",lilygo_maintenance_requested()?"ota_maintenance":state);
    cJSON_AddNumberToObject(o,"session_limit_sec",600);
    cJSON_AddNumberToObject(o,"reply_timeout_sec",30);
    cJSON_AddNumberToObject(o,"session_elapsed_sec",started?(esp_timer_get_time()-started)/1000000:0);
    cJSON_AddBoolToObject(o,"vehicle_awake_detection_verified",false);
}
static void autopid_task(void *pvParameters)
{''')
edit("main/config_server.c", "        lilygo_heap_json(root);",'''        lilygo_heap_json(root);
        extern void lilygo_polling_json(cJSON *root);
        lilygo_polling_json(root);''')
