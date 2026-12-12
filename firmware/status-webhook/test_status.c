// SPDX-License-Identifier: GPL-3.0-only
#include <assert.h>
#include "local_webhook_policy.h"
#include "kangoo_soc.h"
#include "soc_bench_gate.h"
int main(void)
{
    const char *local="http://192.168.1.10:8123/api/webhook/test_id";
    const char *remote="https://ha.example.org/api/webhook/test_id";
    assert(ha_preserve_local_url(local,remote,false));
    assert(!ha_preserve_local_url(local,remote,true));
    assert(!ha_preserve_local_url(local,"https://ha.example.org/api/webhook/other",false));
    assert(!ha_preserve_local_url(local,"http://10.0.0.2:8123/api/webhook/test_id",false));
    assert(!ha_preserve_local_url("http://8.8.8.8/api/webhook/test_id",remote,false));
    assert(!ha_preserve_local_url("http://192.168.1.10@public.example/api/webhook/test_id",remote,false));
    assert(!ha_preserve_local_url(local,"https://u@ha.example.org/api/webhook/test_id",false));
    assert(!ha_preserve_local_url(local,"https://ha.example.org/api/webhook/test_id?x=1",false));
    assert(ha_local_webhook_path("http://10.1.2.3/api/webhook/abc"));
    assert(ha_local_webhook_path("http://172.31.0.1:8123/api/webhook/abc"));
    assert(!ha_local_webhook_path("http://172.32.0.1/api/webhook/abc"));
    assert(!ha_local_webhook_path("http://192.168.1.10:65536/api/webhook/abc"));

    kangoo_soc_t s={0};
    uint8_t request[]={3,0x22,0x20,0x02};
    uint8_t response[]={5,0x62,0x20,0x02,0x0F,0xF6};
    kangoo_soc_observe(&s,0x7EC,0,0,response,6,100);
    assert(!s.seen);
    kangoo_soc_observe(&s,0x7E4,0,0,request,4,200);
    kangoo_soc_observe(&s,0x7EC,0,0,response,6,300);
    assert(s.seen && s.hundredths==8172 && kangoo_soc_fresh(&s,300));
    assert(!kangoo_soc_fresh(&s,300+KANGOO_SOC_MAX_AGE_US+1));
    kangoo_soc_observe(&s,0x7E4,0,0,request,4,400);
    assert(!s.valid);
    kangoo_soc_observe(&s,0x7EC,0,0,response,6,400+KANGOO_SOC_TIMEOUT_US+1);
    assert(!s.valid);
    kangoo_soc_observe(&s,0x7E4,0,0,request,4,2000000);
    kangoo_soc_observe(&s,0x7EC,0,0,response,5,2000100);
    assert(!s.valid);
    kangoo_soc_observe(&s,0x7E4,0,0,request,4,3000000);
    response[4]=0xff;
    kangoo_soc_observe(&s,0x7EC,0,0,response,6,3000100);
    assert(!s.valid);
    soc_bench_gate_t gate={0};
    const char *bad_line="xBENCH SOC ONCE\n";
    for (const char *p=bad_line;*p;++p) assert(!soc_bench_gate_feed(&gate,*p));
    const char *cmd=SOC_BENCH_COMMAND;
    for (const char *p=cmd;*p;++p) assert(!soc_bench_gate_feed(&gate,*p));
    assert(soc_bench_gate_feed(&gate,'\r'));
    assert(!soc_bench_gate_feed(&gate,'\n'));
    for (const char *p=cmd;*p;++p) assert(!soc_bench_gate_feed(&gate,*p));
    assert(!soc_bench_gate_feed(&gate,'\n'));
    return 0;
}
