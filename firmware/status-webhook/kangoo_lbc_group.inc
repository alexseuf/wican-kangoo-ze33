/* Optional LBC batches: native ELM327 transport and parser, one response per group. */
extern void lilygo_lbc_set_pid(uint8_t pid);
static bool lbc_profile_selected(void) {
    return all_pids && all_pids->vehicle_model &&
           strcmp(all_pids->vehicle_model, LBC_PROFILE_NAME)==0;
}
static uint8_t lbc_group_pid(const pid_data2_t *p) {
    if (!lbc_profile_selected() || p->pid_type!=PID_SPECIFIC || !p->cmd) return 0;
    if (!strcmp(p->cmd,"2141\r")) return 0x41;
    if (!strcmp(p->cmd,"2142\r")) return 0x42;
    if (!strcmp(p->cmd,"2104\r")) return 0x04;
    return 0;
}
static bool lbc_eval_group(pid_data2_t *p, uint8_t pid) {
    unsigned count=pid==0x41?62:pid==0x42?34:4;
    if (!p->parameters || p->parameters_count!=count || !p->init) return false;
    if (strcmp(p->init,"ATSH79B\rATFCSH79B\rATFCSD300000\rATFCSM1\rATCRA7BB\r")) return false;
    if (!wc_timer_is_expired(&p->parameters[0].timer)) return true;
    for (unsigned i=0;i<count;i++) {
        parameter_t *param=&p->parameters[i];
        param->value=FLT_MAX; param->failed=true;
        wc_timer_set(&param->timer,60000);
    }
    unsigned group_index=pid==0x04?2:pid-0x41;
    lbc_last_group[group_index]=0;
    send_commands(p->init,2);
    twai_message_t tx_msg={0};
    lilygo_lbc_set_pid(pid);
    lilygo_diag_stage("pid_attempt");
    esp_err_t err=elm327_process_cmd((uint8_t*)p->cmd,strlen(p->cmd),&tx_msg,&autopidQueue);
    lilygo_lbc_set_pid(0);
    if (err!=ESP_OK || xQueueReceive(autopidQueue,&elm327_response,pdMS_TO_TICKS(1000))!=pdPASS ||
        !lbc_response_valid(elm327_response.data,elm327_response.length,pid))
        return false;
    double values[62];
    for(unsigned i=0;i<count;i++){
        parameter_t *param=&p->parameters[i];
        char name[32], expr[48];
        if(pid==0x04){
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
           !isfinite(values[i])) return false;
        if(pid==0x04){
            if(values[i]<0 || values[i]>100) return false; // OVMS Kangoo raw value, provisional.
        }else{
            unsigned mv=lbc_cell_mv(elm327_response.data,i);
            if(mv<2000 || mv>5000 || fabs(values[i]*1000-mv)>0.01) return false;
        }
    }
    for(unsigned i=0;i<count;i++){
        parameter_t *param=&p->parameters[i];
        param->value=round(values[i]*1000.0)/1000.0;
        param->failed=false;
        publish_parameter_mqtt(param);
    }
    lbc_last_group[group_index]=esp_timer_get_time();
    lilygo_diag_stage("value_decoded");
    xEventGroupSetBits(xautopid_event_group, ECU_CONNECTED_BIT);
    return true;
}
static bool lbc_value_fresh(const char *name) {
    unsigned n=0; int consumed=0; unsigned g;
    if (sscanf(name,"HV_C_V_%u%n",&n,&consumed)==1 && !name[consumed] && n>=1 && n<=96)
        g=n<=62?0:1;
    else if (sscanf(name,"HV_T_%u%n",&n,&consumed)==1 && !name[consumed] && n>=1 && n<=4)
        g=2;
    else return true;
    return lbc_snapshot_group[g] && esp_timer_get_time()-lbc_snapshot_group[g]<=75000000LL;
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
