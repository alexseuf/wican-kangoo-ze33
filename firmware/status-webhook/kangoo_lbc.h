// SPDX-License-Identifier: GPL-3.0-only
// Renault LBC read-only group response validation on native WiCAN parser bytes.
#pragma once
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#define LBC_PROFILE_NAME "Renault: Kangoo Z.E. 33 - Cells (experimental)"
static inline bool lbc_read_allowed(uint32_t id, const uint8_t d[8], uint8_t pid) {
    return id==0x79B && d[0]==2 && d[1]==0x21 && d[2]==pid &&
           (pid==0x04 || pid==0x41 || pid==0x42);
}
static inline size_t lbc_offset(size_t payload_offset) {
    return payload_offset < 6 ? payload_offset+2 :
           8+((payload_offset-6)/7)*8+1+(payload_offset-6)%7;
}
static inline bool lbc_response_valid(const uint8_t *d, size_t n, uint8_t pid) {
    if (!d || n<8 || (d[0]&0xf0)!=0x10 || d[2]!=0x61 || d[3]!=pid) return false;
    size_t len=((size_t)(d[0]&15)<<8)|d[1];
    if ((pid==0x41 && len!=126) || (pid==0x42 && len!=70) ||
        (pid==0x04 && (len<14 || len>128))) return false;
    if (pid!=0x41 && pid!=0x42 && pid!=0x04) return false;
    size_t frames=1+(len-6+6)/7;
    if(n!=frames*8) return false;
    for(size_t i=1;i<frames;i++) if(d[i*8]!=(0x20|(i&15))) return false;
    return true;
}
static inline unsigned lbc_cell_mv(const uint8_t *d,size_t index) {
    size_t i=2+index*2;
    return ((unsigned)d[lbc_offset(i)]<<8)|d[lbc_offset(i+1)];
}
