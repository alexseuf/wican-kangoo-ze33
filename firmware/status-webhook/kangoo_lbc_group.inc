/* Optional LBC batches: native ELM327 transport and parser, one response per group. */
extern void lilygo_lbc_set_pid(uint8_t pid);
static portMUX_TYPE lbc_diag_lock=portMUX_INITIALIZER_UNLOCKED;
static struct {
    lbc_wire_t wire;
    unsigned attempts, decoded, parser_bytes;
    const char *result;
} lbc_diag[LBC_GROUP_COUNT];
static uint8_t lbc_temperature_raw[4];
static bool lbc_temperature_raw_valid;
static unsigned lbc_index(uint8_t pid) {return pid==0x41?0:pid==0x42?1:pid==0x04?2:pid==0x66?3:4;}
void lilygo_lbc_wire_result(uint8_t pid,const lbc_wire_t *wire) {
    if(!lbc_pid_supported(pid)) return;
    portENTER_CRITICAL(&lbc_diag_lock);
    lbc_diag[lbc_index(pid)].wire=*wire;
    portEXIT_CRITICAL(&lbc_diag_lock);
}
static bool lbc_result(uint8_t pid,const char *reason,unsigned n,bool ok) {
    unsigned i=lbc_index(pid);
    portENTER_CRITICAL(&lbc_diag_lock);
    lbc_diag[i].result=reason;
    lbc_diag[i].parser_bytes=n;
    if(ok) ++lbc_diag[i].decoded;
    portEXIT_CRITICAL(&lbc_diag_lock);
    return ok;
}
void lilygo_lbc_diag_json(cJSON *root) {
    __typeof__(lbc_diag) copy;
    uint8_t raw[4]; bool raw_valid;
    portENTER_CRITICAL(&lbc_diag_lock);
    memcpy(copy,lbc_diag,sizeof(copy));
    memcpy(raw,lbc_temperature_raw,sizeof(raw));
    raw_valid=lbc_temperature_raw_valid;
    portEXIT_CRITICAL(&lbc_diag_lock);
    cJSON *o=cJSON_AddObjectToObject(root,"lbc_diagnostics");
    if(!o) return;
    const char *names[]={"2141","2142","2104","2166","2161"};
    for(unsigned i=0;i<LBC_GROUP_COUNT;i++) {
        cJSON *g=cJSON_AddObjectToObject(o,names[i]);
        if(!g) continue;
        cJSON_AddNumberToObject(g,"attempts",copy[i].attempts);
        cJSON_AddNumberToObject(g,"decoded",copy[i].decoded);
        cJSON_AddStringToObject(g,"result",copy[i].result?copy[i].result:"not_attempted");
        cJSON_AddStringToObject(g,"wire_result",copy[i].wire.reason?copy[i].wire.reason:"no_frames");
        cJSON_AddNumberToObject(g,"declared_bytes",copy[i].wire.declared);
        cJSON_AddNumberToObject(g,"remaining_bytes",copy[i].wire.remaining);
        cJSON_AddNumberToObject(g,"accepted_frames",copy[i].wire.frames);
        cJSON_AddNumberToObject(g,"last_dlc",copy[i].wire.last_dlc);
        cJSON_AddNumberToObject(g,"parser_bytes",copy[i].parser_bytes);
    }
    cJSON_AddStringToObject(o,"temperature_encoding","offset_minus_40_provisional");
    cJSON_AddBoolToObject(o,"temperature_offset_verified",false);
    cJSON_AddNumberToObject(o,"temperature_offset_c",-40);
    if(raw_valid) {
        cJSON *a=cJSON_AddArrayToObject(o,"temperature_raw");
        if(a) for(unsigned i=0;i<4;i++) cJSON_AddItemToArray(a,cJSON_CreateNumber(raw[i]));
    }
    // All profile parameters are immutable after initial configuration load.
    // Avoid waiting on the polling task or copying a large metadata object.
    if(all_pids && all_pids->mutex && xSemaphoreTake(all_pids->mutex,0)==pdTRUE) {
        cJSON *p=cJSON_AddObjectToObject(o,"profile");
        if(p) {
            cJSON_AddStringToObject(p,"active_model",all_pids->vehicle_model?all_pids->vehicle_model:"");
            cJSON_AddStringToObject(p,"polling",all_pids->autopid_polling?all_pids->autopid_polling:"");
            cJSON_AddNumberToObject(p,"configured_pid_count",all_pids->pid_count);
            unsigned count=0; bool hv=false;
            for(unsigned i=0;i<all_pids->pid_count;i++) {
                pid_data2_t *d=&all_pids->pids[i];
                if((d->pid_type==PID_STD && !all_pids->pid_std_en) ||
                   (d->pid_type==PID_CUSTOM && !all_pids->pid_custom_en) ||
                   (d->pid_type==PID_SPECIFIC && !all_pids->pid_specific_en)) continue;
                count+=d->parameters_count;
                for(unsigned j=0;d->parameters && j<d->parameters_count;j++) {
                    parameter_t *v=&d->parameters[j];
                    if(v->name && !strcmp(v->name,"HV_V")) {
                        hv=true;
                        cJSON_AddStringToObject(p,"hv_expression",v->expression?v->expression:"");
                    }
                }
            }
            cJSON_AddNumberToObject(p,"enabled_parameter_count",count);
            cJSON_AddBoolToObject(p,"hv_configured",hv);
        }
        xSemaphoreGive(all_pids->mutex);
    }
}
static bool lbc_profile_selected(void) {
    return all_pids && all_pids->vehicle_model &&
           (strcmp(all_pids->vehicle_model, LBC_PROFILE_NAME)==0 ||
            strcmp(all_pids->vehicle_model, LBC_COUNTER_PROFILE_NAME)==0);
}
static uint8_t lbc_group_pid(const pid_data2_t *p) {
    if (!lbc_profile_selected() || p->pid_type!=PID_SPECIFIC || !p->cmd) return 0;
    if (!strcmp(p->cmd,"2141\r")) return 0x41;
    if (!strcmp(p->cmd,"2142\r")) return 0x42;
    if (!strcmp(p->cmd,"2104\r")) return 0x04;
    if (!strcmp(all_pids->vehicle_model,LBC_COUNTER_PROFILE_NAME)) {
        if (!strcmp(p->cmd,"2166\r")) return 0x66;
        if (!strcmp(p->cmd,"2161\r")) return 0x61;
    }
    return 0;
}
static bool lbc_eval_group(pid_data2_t *p, uint8_t pid) {
    unsigned count=lbc_group_count(pid);
    if (!count) return false;
    if (!p->parameters || p->parameters_count!=count || !p->init)
        return lbc_result(pid,"invalid_group_config",0,false);
    if (strcmp(p->init,"ATSH79B\rATFCSH79B\rATFCSD300000\rATFCSM1\rATCRA7BB\r"))
        return lbc_result(pid,"invalid_group_init",0,false);
    if (!wc_timer_is_expired(&p->parameters[0].timer)) return true;
    for (unsigned i=0;i<count;i++) {
        parameter_t *param=&p->parameters[i];
        param->value=FLT_MAX; param->failed=true;
        wc_timer_set(&param->timer,lbc_period_ms(pid));
    }
    unsigned group_index=lbc_index(pid);
    portENTER_CRITICAL(&lbc_diag_lock);
    memset(&lbc_diag[group_index].wire,0,sizeof(lbc_wire_t));
    ++lbc_diag[group_index].attempts;
    lbc_diag[group_index].result="running";
    lbc_diag[group_index].parser_bytes=0;
    if(pid==0x04) lbc_temperature_raw_valid=false;
    portEXIT_CRITICAL(&lbc_diag_lock);
    lbc_last_group[group_index]=0;
    lilygo_heap_sample(LILYGO_HEAP_LBC_BEGIN);
    send_commands(p->init,2);
    twai_message_t tx_msg={0};
    lilygo_lbc_set_pid(pid);
    lilygo_diag_stage("pid_attempt");
    esp_err_t err=elm327_process_cmd((uint8_t*)p->cmd,strlen(p->cmd),&tx_msg,&autopidQueue);
    lilygo_lbc_set_pid(0);
    lilygo_heap_sample(LILYGO_HEAP_LBC_RESPONSE);
    if (err!=ESP_OK) return lbc_result(pid,"command_error",0,false);
    if (xQueueReceive(autopidQueue,&elm327_response,pdMS_TO_TICKS(1000))!=pdPASS)
        return lbc_result(pid,"queue_timeout",0,false);
    if (!lbc_diag[group_index].wire.reason ||
        strcmp(lbc_diag[group_index].wire.reason,"complete"))
        return lbc_result(pid,"wire_incomplete_or_rejected",elm327_response.length,false);
    if (!lbc_response_valid(elm327_response.data,elm327_response.length,pid))
        return lbc_result(pid,"parser_validation",elm327_response.length,false);
    double values[62];
    uint8_t raw[4]={0};
    for(unsigned i=0;i<count;i++){
        parameter_t *param=&p->parameters[i];
        char name[32], expr[48];
        if(pid==0x66 || pid==0x61){
            snprintf(name,sizeof(name),"%s",pid==0x61?"BMS_SOH_MIN":i==0?"BMS_QUICK_CHARGE_COUNT":"BMS_NORMAL_CHARGE_COUNT");
            snprintf(expr,sizeof(expr),"%s",pid==0x61?"B13*0.5":i==0?"[B4:B5]":"[B6:B7]");
        }else if(pid==0x04){
            snprintf(name,sizeof(name),"HV_T_%u",i+1);
            snprintf(expr,sizeof(expr),"B%u",(unsigned)lbc_offset(4+i*3));
        }else{
            unsigned cell=(pid==0x41?0:62)+i+1;
            size_t hi=lbc_offset(2+i*2), lo=lbc_offset(3+i*2);
            snprintf(name,sizeof(name),"HV_C_V_%03u",cell);
            if(lo==hi+1) snprintf(expr,sizeof(expr),"[B%u:B%u]*0.001",(unsigned)hi,(unsigned)lo);
            else snprintf(expr,sizeof(expr),"(B%u*256+B%u)*0.001",(unsigned)hi,(unsigned)lo);
        }
        if(!param->name || !param->expression || strcmp(param->name,name) || strcmp(param->expression,expr) ||
           !evaluate_expression((uint8_t*)param->expression,elm327_response.data,0,&values[i]) ||
           !isfinite(values[i])) return lbc_result(pid,"expression_validation",elm327_response.length,false);
        if(pid==0x66 || pid==0x61){
            double checked;
            if(!lbc_counter_value(elm327_response.data,elm327_response.length,pid,i,&checked) ||
               fabs(values[i]-checked)>0.0001)
                return lbc_result(pid,"counter_range_or_scale",elm327_response.length,false);
        }else if(pid==0x04){
            unsigned b=elm327_response.data[lbc_offset(4+i*3)];
            int corrected;
            if(values[i]!=(double)b || !lbc_temperature_c(b,&corrected))
                return lbc_result(pid,"raw_temperature_range",elm327_response.length,false);
            raw[i]=(uint8_t)b;
            values[i]=(double)corrected;
        }else{
            unsigned mv=lbc_cell_mv(elm327_response.data,i);
            if(mv<2000 || mv>5000 || fabs(values[i]*1000-mv)>0.01)
                return lbc_result(pid,"cell_range_or_scale",elm327_response.length,false);
        }
    }
    for(unsigned i=0;i<count;i++){
        parameter_t *param=&p->parameters[i];
        param->value=round(values[i]*1000.0)/1000.0;
        param->failed=false;
        publish_parameter_mqtt(param);
    }
    if(pid==0x04) {
        portENTER_CRITICAL(&lbc_diag_lock);
        memcpy(lbc_temperature_raw,raw,sizeof(raw));
        lbc_temperature_raw_valid=true;
        portEXIT_CRITICAL(&lbc_diag_lock);
    }
    lbc_last_group[group_index]=esp_timer_get_time();
    lilygo_diag_stage("value_decoded");
    xEventGroupSetBits(xautopid_event_group, ECU_CONNECTED_BIT);
    lilygo_heap_sample(LILYGO_HEAP_LBC_DECODED);
    return lbc_result(pid,"decoded",elm327_response.length,true);
}
static bool lbc_value_fresh(const char *name) {
    unsigned n=0; int consumed=0; unsigned g;
    if (sscanf(name,"HV_C_V_%u%n",&n,&consumed)==1 && !name[consumed] && n>=1 && n<=96)
        g=n<=62?0:1;
    else if (sscanf(name,"HV_T_%u%n",&n,&consumed)==1 && !name[consumed] && n>=1 && n<=4)
        g=2;
    else if (!strcmp(name,"BMS_QUICK_CHARGE_COUNT") || !strcmp(name,"BMS_NORMAL_CHARGE_COUNT")) g=3;
    else if (!strcmp(name,"BMS_SOH_MIN")) g=4;
    else return true;
    return lbc_snapshot_group[g] && esp_timer_get_time()-lbc_snapshot_group[g]<=(g>=3?315000000LL:75000000LL);
}
static bool lbc_add_summary(cJSON *root) {
    if(!root || !lbc_snapshot_group[0] || !lbc_snapshot_group[1]) return false;
    int64_t now=esp_timer_get_time();
    if(now-lbc_snapshot_group[0]>75000000LL || now-lbc_snapshot_group[1]>75000000LL ||
       llabs(lbc_snapshot_group[0]-lbc_snapshot_group[1])>10000000LL) return false;
    unsigned min=UINT32_MAX,max=0,min_no=0,max_no=0,sum=0;
    for(unsigned i=1;i<=96;i++){
        char name[24]; snprintf(name,sizeof(name),"HV_C_V_%03u",i);
        cJSON *item=cJSON_GetObjectItemCaseSensitive(root,name);
        if(!cJSON_IsNumber(item) || !isfinite(item->valuedouble) ||
           item->valuedouble<2 || item->valuedouble>5) return false;
        unsigned mv=(unsigned)lround(item->valuedouble*1000);
        sum+=mv;
        if(mv<min){min=mv;min_no=i;}
        if(mv>max){max=mv;max_no=i;}
    }
    cJSON_AddNumberToObject(root,"HV_C_V_MIN",min/1000.0);
    cJSON_AddNumberToObject(root,"HV_C_V_MAX",max/1000.0);
    cJSON_AddNumberToObject(root,"HV_C_V_AVG",sum/96000.0);
    cJSON_AddNumberToObject(root,"HV_C_V_DELTA_MV",max-min);
    cJSON_AddNumberToObject(root,"HV_C_V_MIN_NO",min_no);
    cJSON_AddNumberToObject(root,"HV_C_V_MAX_NO",max_no);
    return true;
}
static void lbc_summary_metadata(cJSON *root) {
    if(!lbc_profile_selected()) return;
    const char *names[]={"HV_C_V_MIN","HV_C_V_MAX","HV_C_V_AVG","HV_C_V_DELTA_MV","HV_C_V_MIN_NO","HV_C_V_MAX_NO"};
    for(unsigned i=0;i<6;i++){
        cJSON *o=cJSON_AddObjectToObject(root,names[i]);
        if(o){cJSON_AddStringToObject(o,"unit",i<3?"V":i==3?"mV":"");
              cJSON_AddStringToObject(o,"class",i<4?"voltage":"none");}
    }
}
