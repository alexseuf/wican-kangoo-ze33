#!/usr/bin/env python3
"""Optional Kangoo LBC profile using native AutoPID/ELM327."""
from pathlib import Path
import shutil
import sys
root=Path(sys.argv[1])
overlay=Path(__file__).resolve().parent
def edit(path,old,new):
    p=root/path
    s=p.read_text()
    if s.count(old)!=1:
        raise SystemExit(f"LBC anchor {path}: {s.count(old)} {old[:90]!r}")
    p.write_text(s.replace(old,new,1))
shutil.copyfile(overlay/"kangoo_lbc.h",root/"main/kangoo_lbc.h")
edit("main/can.c",'#include "lilygo_can_diag.h"','#include "lilygo_can_diag.h"\n#include "kangoo_lbc.h"')
edit("main/can.c","static bool request_started;","""static bool request_started;
static uint32_t request_id;
static uint8_t lbc_pid;
void lilygo_lbc_set_pid(uint8_t pid)
{
    if (lilygo_autopid_owner && xTaskGetCurrentTaskHandle()==lilygo_autopid_owner)
        lbc_pid=pid;
}""")
edit("main/can.c",'''    if (message->extd || message->rtr || message->identifier != 0x7E4 ||
        message->data_length_code != 8 ||
        !((message->data[0] == 3 && message->data[1] == 0x22) ||
          message->data[0] == 0x30))
        return diag_send_result(ESP_ERR_NOT_SUPPORTED, "frame_not_allowlisted");''','''    bool evc_read = message->identifier==0x7E4 && message->data[0]==3 && message->data[1]==0x22;
    bool lbc_read = lbc_read_allowed(message->identifier,message->data,lbc_pid);
    bool flow = message->data[0]==0x30 && request_started && message->identifier==request_id &&
                (request_id==0x7E4 || (request_id==0x79B && lbc_pid));
    if (message->extd || message->rtr || message->data_length_code!=8 ||
        !(evc_read || lbc_read || flow))
        return diag_send_result(ESP_ERR_NOT_SUPPORTED, "frame_not_allowlisted");''')
edit("main/can.c","    if (message->data[0] == 3) {","    if (evc_read || lbc_read) {\n        request_id=message->identifier;")
edit("main/elm327.c",'#include "lilygo_can_diag.h"','#include "lilygo_can_diag.h"\n#include "kangoo_lbc.h"')
edit("main/elm327.c","\tuint8_t number_of_rsp = 0;","""\tuint8_t number_of_rsp = 0;
    lbc_wire_t lbc_wire={0};
    bool lbc_request=txframe.identifier==0x79B;""")
edit("main/elm327.c","""\t\t\tif(elm327_should_receive(&rx_frame))
\t\t\t{""","""\t\t\tif(elm327_should_receive(&rx_frame))
\t\t\t{
                if (lbc_request) {
                    if (rx_frame.identifier!=0x7BB || rx_frame.extd || rx_frame.rtr) {
                        lbc_wire.reason="unexpected_header";
                        rsp_found=0;
                        break;
                    }
                    if (!lbc_wire_accept(&lbc_wire,rx_frame.data,rx_frame.data_length_code,txframe.data[2])) {
                        rsp_found=0;
                        break;
                    }
                }""")
edit("main/elm327.c","    if (!lilygo_diag_request_ok()) {","""    if (lbc_request) {
        lilygo_lbc_wire_result(txframe.data[2],&lbc_wire);
        if (!lbc_wire.frames || lbc_wire.remaining ||
            !lbc_wire.reason || strcmp(lbc_wire.reason,"complete")) rsp_found=0;
    }
    if (!lilygo_diag_request_ok()) {""")
edit("main/config_server.c","    lilygo_diag_json(root);","""    lilygo_diag_json(root);
    extern void lilygo_lbc_diag_json(cJSON *root);
    lilygo_lbc_diag_json(root);""")
edit("main/autopid.c",'#include "lilygo_can_diag.h"','#include "lilygo_can_diag.h"\n#include "kangoo_lbc.h"')
edit("main/autopid.c","static uint32_t autopid_values_count = 0;","static uint32_t autopid_values_count = 0;\nstatic int64_t lbc_last_group[LBC_GROUP_COUNT], lbc_snapshot_group[LBC_GROUP_COUNT];\nstatic bool lbc_value_fresh(const char *name);\nstatic bool lbc_add_summary(cJSON *root);\nstatic void lbc_summary_metadata(cJSON *root);")
edit("main/autopid.c","                parse_elm327_response(auto_pid_buf, &response);","                memset(response.data,0,sizeof(response.data));\n                parse_elm327_response(auto_pid_buf, &response);")
edit("main/autopid.c",'''        char* formatted = formatNumberPrecision(item->valuedouble);
        item->valuedouble = atof(formatted);''','''        if (item->string && !strncmp(item->string,"HV_C_V_",7))
            item->valuedouble=round(item->valuedouble*1000.0)/1000.0;
        else {
            char* formatted = formatNumberPrecision(item->valuedouble);
            item->valuedouble = atof(formatted);
        }''')
p=root/"main/autopid.c"
s=p.read_text()
start=s.index("    autopid_values = malloc(sizeof(autopid_value_t) * all_pids->pid_count);")
end=s.index("    autopid_values_count = all_pids->pid_count;",start)+len("    autopid_values_count = all_pids->pid_count;")
s=s[:start]+'''    uint32_t count=0;
    for (uint32_t i=0;i<all_pids->pid_count;i++) {
        pid_data2_t *p=&all_pids->pids[i];
        if ((p->pid_type==PID_STD && !all_pids->pid_std_en) ||
            (p->pid_type==PID_CUSTOM && !all_pids->pid_custom_en) ||
            (p->pid_type==PID_SPECIFIC && !all_pids->pid_specific_en)) continue;
        count+=p->parameters_count;
    }
    if (!count) return;
    autopid_values=calloc(count,sizeof(autopid_value_t));
    if (!autopid_values) return;
    for (uint32_t i=0;i<all_pids->pid_count;i++) {
        pid_data2_t *p=&all_pids->pids[i];
        if ((p->pid_type==PID_STD && !all_pids->pid_std_en) ||
            (p->pid_type==PID_CUSTOM && !all_pids->pid_custom_en) ||
            (p->pid_type==PID_SPECIFIC && !all_pids->pid_specific_en)) continue;
        for(uint32_t j=0;j<p->parameters_count;j++) {
            parameter_t *param=&p->parameters[j];
            param->value=FLT_MAX; param->failed=true;
            autopid_value_t *dest=&autopid_values[autopid_values_count++];
            dest->name=param->name;
            dest->value=FLT_MAX; dest->sensor_type=param->sensor_type;
        }
    }'''+s[end:]
p.write_text(s)
edit("main/autopid.c","                                curr_pid->parameters->period = all_pids->cycle;\n                                curr_pid->parameters->timer = 0;\n                                curr_pid->parameters->value = FLT_MAX;","""                                if (!curr_pid->parameters || !param_count) {
                                    curr_pid->parameters_count=0;
                                    pid_index++;
                                    continue;
                                }
                                curr_pid->parameters->period = all_pids->cycle;
                                curr_pid->parameters->timer = 0;
                                curr_pid->parameters->value = FLT_MAX;""")
edit("main/autopid.c","    xSemaphoreGive(autopid_values_mutex);\n    xSemaphoreGive(all_pids->mutex);","    memcpy(lbc_snapshot_group,lbc_last_group,sizeof(lbc_snapshot_group));\n    xSemaphoreGive(autopid_values_mutex);\n    xSemaphoreGive(all_pids->mutex);")
edit("main/autopid.c","            limitJsonDecimalPrecision(root);\n            json_str = cJSON_PrintUnformatted(root);","            lbc_add_summary(root);\n            limitJsonDecimalPrecision(root);\n            json_str = cJSON_PrintUnformatted(root);")
edit("main/autopid.c","if (value->name && value->value != FLT_MAX) {","if (value->name && value->value != FLT_MAX && lbc_value_fresh(value->name)) {")
edit("main/autopid.c",'''        DEBUG_LOGE(TAG, "Failed to create JSON object");
        return NULL;''','''        DEBUG_LOGE(TAG, "Failed to create JSON object");
        xSemaphoreGive(all_pids->mutex);
        return NULL;''')
edit("main/autopid.c","    response_str = cJSON_PrintUnformatted(parameters_object);","    lbc_summary_metadata(parameters_object);\n    response_str = cJSON_PrintUnformatted(parameters_object);")
# The earlier diagnostics overlay inserts the owner initialization immediately
# after the opening brace, which is preserved here.
edit("main/autopid.c","static void autopid_task(void *pvParameters)\n{",(overlay/"kangoo_lbc_group.inc").read_text()+"\nstatic void autopid_task(void *pvParameters)\n{")
edit("main/autopid.c","""            // Loop through parameters
            for(uint32_t p = 0; p < curr_pid->parameters_count; p++) ""","""            uint8_t group_pid=lbc_group_pid(curr_pid);
            if (group_pid) {
                bool due=curr_pid->parameters && curr_pid->parameters_count &&
                         wc_timer_is_expired(&curr_pid->parameters[0].timer);
                lbc_eval_group(curr_pid,group_pid);
                if (due) previous_pid_type=PID_MAX;
                continue;
            }
            // Loop through parameters
            for(uint32_t p = 0; p < curr_pid->parameters_count; p++) """)
