// SPDX-License-Identifier: GPL-3.0-only
// Renault LBC read-only group response validation on native WiCAN parser bytes.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#define LBC_PROFILE_NAME "Renault: Kangoo Z.E. 33 - Cells (experimental)"
#define LBC_COUNTER_PROFILE_NAME "Renault: Kangoo Z.E. 33 - Cells + BMS counters (experimental)"
#define LBC_GROUP_COUNT 5
static inline bool lbc_pid_supported(uint8_t pid) {
    return pid==0x04 || pid==0x41 || pid==0x42 || pid==0x66 || pid==0x61;
}
static inline unsigned lbc_group_count(uint8_t pid) {
    return pid==0x41?62:pid==0x42?34:pid==0x04?4:pid==0x66?2:pid==0x61?1:0;
}
static inline uint32_t lbc_period_ms(uint8_t pid) {
    return pid==0x66 || pid==0x61 ? 300000 : 60000;
}
static inline bool lbc_read_allowed(uint32_t id, const uint8_t d[8], uint8_t pid) {
    return id==0x79B && d[0]==2 && d[1]==0x21 && d[2]==pid &&
           lbc_pid_supported(pid);
}
static inline size_t lbc_offset(size_t payload_offset) {
    return payload_offset < 6 ? payload_offset+2 :
           8+((payload_offset-6)/7)*8+1+(payload_offset-6)%7;
}
/* Preserve native padded ELM327 representation. Accept a short final
 * consecutive frame only when all declared payload bytes are present. */
typedef struct {
    size_t declared, remaining, frames;
    unsigned last_dlc;
    const char *reason;
} lbc_wire_t;
static inline bool lbc_length_valid(uint8_t pid,size_t len) {
    return (pid==0x41 && len==126) || (pid==0x42 && (len==70 || len==74)) ||
           (pid==0x04 && len>=14 && len<=128) ||
           (pid==0x66 && len==14) || (pid==0x61 && len==20);
}
static inline bool lbc_wire_accept(lbc_wire_t *s,uint8_t d[8],unsigned dlc,uint8_t pid) {
    s->last_dlc=dlc;
    if(dlc<2 || dlc>8) {s->reason="invalid_dlc";return false;}
    if(!s->frames) {
        s->declared=((size_t)(d[0]&15)<<8)|d[1];
        if(dlc!=8 || (d[0]&0xf0)!=0x10 || d[2]!=0x61 || d[3]!=pid) {
            s->reason="first_frame_header";return false;
        }
        if(!lbc_length_valid(pid,s->declared)) {s->reason="declared_length";return false;}
        s->remaining=s->declared-6;
    } else {
        if(!s->remaining || d[0]!=(0x20|(s->frames&15))) {
            s->reason="sequence_or_extra_frame";return false;
        }
        size_t needed=s->remaining>7?7:s->remaining;
        if(dlc<needed+1) {s->reason="truncated_frame";return false;}
        for(unsigned i=dlc;i<8;i++) d[i]=0;
        s->remaining-=needed;
    }
    ++s->frames;
    s->reason=s->remaining?"incomplete":"complete";
    return true;
}
void lilygo_lbc_wire_result(uint8_t pid,const lbc_wire_t *wire);
static inline bool lbc_response_valid(const uint8_t *d, size_t n, uint8_t pid) {
    if (!d || n<8 || (d[0]&0xf0)!=0x10 || d[2]!=0x61 || d[3]!=pid) return false;
    size_t len=((size_t)(d[0]&15)<<8)|d[1];
    if (!lbc_length_valid(pid,len)) return false;
    size_t frames=1+(len-6+6)/7;
    if(n!=frames*8) return false;
    for(size_t i=1;i<frames;i++) if(d[i*8]!=(0x20|(i&15))) return false;
    return true;
}
static inline unsigned lbc_cell_mv(const uint8_t *d,size_t index) {
    size_t i=2+index*2;
    return ((unsigned)d[lbc_offset(i)]<<8)|d[lbc_offset(i+1)];
}

// Provisional Kangoo module temperature conversion. Keep old profile raw
// expressions valid and apply offset exactly once at group decode.
static inline bool lbc_temperature_c(unsigned raw,int *out) {
    if(!out || raw>100) return false;
    *out=(int)raw-40;
    return true;
}

// Source-derived experimental counters. 2166 data starts after 61 66.
// 2161 byte 10 (payload index) is raw SOH*2 in the Kangoo reference;
// CanZE ZOE describes this position as minimum SOH, not the average.
static inline bool lbc_counter_value(const uint8_t *d,size_t n,uint8_t pid,unsigned i,double *out) {
    if(!out || !lbc_response_valid(d,n,pid)) return false;
    if(pid==0x66 && i<2) {
        size_t k=2+2*i;
        unsigned v=((unsigned)d[lbc_offset(k)]<<8)|d[lbc_offset(k+1)];
        if(v==65535) return false; // possible unavailable sentinel
        *out=v; return true;
    }
    if(pid==0x61 && i==0) {
        unsigned v=d[lbc_offset(10)];
        if(v>210) return false;
        *out=v*0.5; return true;
    }
    return false;
}
