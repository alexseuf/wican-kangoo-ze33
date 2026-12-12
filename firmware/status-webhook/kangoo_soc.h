// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define KANGOO_SOC_REQUEST_ID 0x7E4u
#define KANGOO_SOC_RESPONSE_ID 0x7ECu
#define KANGOO_SOC_TIMEOUT_US 1000000LL
#define KANGOO_SOC_MAX_AGE_US 30000000LL

typedef struct {
    bool pending, seen, valid;
    int64_t request_us, sample_us;
    uint16_t hundredths;
} kangoo_soc_t;

// Passive observer only. Pair with a physical read request observed on the bus.
// No TX, no retries, no general ISO-TP reassembly or unsupported DID decoding.
static inline void kangoo_soc_observe(kangoo_soc_t *s, uint32_t id,
    bool ext, bool rtr, const uint8_t *d, size_t n, int64_t now)
{
    if (ext || rtr || n>8 || !d) return;
    if (id==KANGOO_SOC_REQUEST_ID) {
        s->pending=n>=4 && d[0]==3 && d[1]==0x22 && d[2]==0x20 && d[3]==0x02;
        if (s->pending) { s->request_us=now; s->valid=false; }
        return;
    }
    if (id!=KANGOO_SOC_RESPONSE_ID || !s->pending) return;
    s->pending=false;
    if (now<s->request_us || now-s->request_us>KANGOO_SOC_TIMEOUT_US ||
        n<6 || d[0]<5 || d[0]>n-1 ||
        d[1]!=0x62 || d[2]!=0x20 || d[3]!=0x02) return;
    unsigned raw=((unsigned)d[4]<<8)|d[5];
    if (raw>5000) return;
    s->hundredths=(uint16_t)(raw*2);
    s->sample_us=now;
    s->seen=s->valid=true;
}

static inline bool kangoo_soc_fresh(const kangoo_soc_t *s, int64_t now)
{
    return s->valid && now>=s->sample_us && now-s->sample_us<=KANGOO_SOC_MAX_AGE_US;
}
