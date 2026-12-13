#include <assert.h>
#include <string.h>
#include "kangoo_lbc.h"
static size_t build(uint8_t *d, uint8_t pid, unsigned count) {
    size_t len=2+count*2, frames=1+(len-6+6)/7;
    memset(d,0,frames*8);
    d[0]=0x10|(len>>8);d[1]=len;d[2]=0x61;d[3]=pid;
    for(size_t i=1;i<frames;i++)d[i*8]=0x20|(i&15);
    for(unsigned i=0;i<count;i++){
        unsigned mv=3650+i;d[lbc_offset(2+i*2)]=mv>>8;d[lbc_offset(3+i*2)]=mv&255;
    }
    return frames*8;
}
int main(void){
    uint8_t d[256],req[8]={2,0x21,0x41};
    assert(lbc_read_allowed(0x79b,req,0x41));
    assert(!lbc_read_allowed(0x79b,req,0));
    assert(!lbc_read_allowed(0x7e4,req,0x41));
    req[1]=0x2e;assert(!lbc_read_allowed(0x79b,req,0x41));
    for(unsigned g=0;g<2;g++){
        unsigned count=g?34:62;uint8_t pid=g?0x42:0x41;size_t n=build(d,pid,count);
        assert(lbc_response_valid(d,n,pid));
        lbc_wire_t wire={0};
        size_t remaining=2+count*2-6;
        for(size_t i=0;i<n/8;i++){
            unsigned dlc=i==0?8:(remaining>=7?8:remaining+1);
            assert(lbc_wire_accept(&wire,d+i*8,dlc,pid));
            if(i) remaining-=remaining>=7?7:remaining;
        }
        assert(wire.remaining==0 && !strcmp(wire.reason,"complete"));
        assert(wire.last_dlc==2);
        assert(lbc_response_valid(d,n,pid));
        wire=(lbc_wire_t){0};
        assert(lbc_wire_accept(&wire,d,8,pid));
        assert(!lbc_wire_accept(&wire,d+8,7,pid));
        assert(!strcmp(wire.reason,"truncated_frame"));
        wire=(lbc_wire_t){0};
        assert(lbc_wire_accept(&wire,d,8,pid));
        d[8]^=1;
        assert(!lbc_wire_accept(&wire,d+8,8,pid));
        d[8]^=1;
        for(unsigned i=0;i<count;i++)assert(lbc_cell_mv(d,i)==3650+i);
        assert(!lbc_response_valid(d,n-8,pid));
        assert(!lbc_response_valid(d,n,pid==0x41?0x42:0x41));
        d[8]^=1;assert(!lbc_response_valid(d,n,pid));
    }
    // Measured Kangoo response: 74 bytes including 61 42; first 68
    // data bytes are candidate cell values, last four bytes are unknown.
    for(unsigned padded=0;padded<2;padded++){
        size_t n=build(d,0x42,34);
        assert(n==88);
        d[1]=74;
        for(unsigned j=0;j<4;j++) d[lbc_offset(70+j)]=0xa1+j;
        lbc_wire_t w={0};
        for(size_t i=0;i<11;i++){
            unsigned dlc=(i==10 && !padded)?6:8;
            assert(lbc_wire_accept(&w,d+i*8,dlc,0x42));
        }
        assert(w.frames==11 && w.remaining==0 && !strcmp(w.reason,"complete"));
        assert(w.last_dlc==(padded?8:6));
        assert(lbc_response_valid(d,n,0x42));
        for(unsigned i=0;i<34;i++) assert(lbc_cell_mv(d,i)==3650+i);
        for(unsigned j=0;j<4;j++) assert(d[lbc_offset(70+j)]==0xa1+j);
        assert(!lbc_response_valid(d,n-8,0x42));
        w=(lbc_wire_t){0};
        for(size_t i=0;i<10;i++) assert(lbc_wire_accept(&w,d+i*8,8,0x42));
        assert(!lbc_wire_accept(&w,d+80,5,0x42));
        assert(!strcmp(w.reason,"truncated_frame"));
        w=(lbc_wire_t){0};
        for(size_t i=0;i<10;i++) assert(lbc_wire_accept(&w,d+i*8,8,0x42));
        d[80]^=1; assert(!lbc_wire_accept(&w,d+80,8,0x42)); d[80]^=1;
        d[1]=73; w=(lbc_wire_t){0};
        assert(!lbc_wire_accept(&w,d,8,0x42));
        assert(!lbc_response_valid(d,n,0x42));
    }
    // Synthetic complete ISO-TP fixtures, not a captured vehicle response.
    for(unsigned j=0;j<2;j++){
        uint8_t pid=j?0x61:0x66;
        size_t len=j?20:14;
        memset(d,0,24);
        d[0]=0x10;d[1]=len;d[2]=0x61;d[3]=pid;d[8]=0x21;d[16]=0x22;
        d[4]=0;d[5]=12;d[6]=0x04;d[7]=0xd2;d[13]=172;
        lbc_wire_t w={0};
        assert(lbc_wire_accept(&w,d,8,pid));
        assert(lbc_wire_accept(&w,d+8,8,pid));
        assert(lbc_wire_accept(&w,d+16,j?8:2,pid));
        assert(w.remaining==0 && !strcmp(w.reason,"complete"));
        double val;
        assert(lbc_counter_value(d,24,pid,0,&val) && val==(j?86:12));
        if(!j) {
            assert(lbc_counter_value(d,24,pid,1,&val) && val==1234);
            d[6]=d[7]=255;
            assert(!lbc_counter_value(d,24,pid,1,&val));
        } else {
            d[13]=255;assert(!lbc_counter_value(d,24,pid,0,&val));
        }
        assert(!lbc_counter_value(d,16,pid,0,&val));
        d[16]=0x23;assert(!lbc_response_valid(d,24,pid));
        d[16]=0x22;d[1]=len-1;assert(!lbc_response_valid(d,24,pid));
        uint8_t read[8]={2,0x21,pid};
        assert(lbc_read_allowed(0x79b,read,pid));
        assert(!lbc_read_allowed(0x79b,read,0));
        assert(!lbc_read_allowed(0x7e4,read,pid));
        read[1]=0x3b;assert(!lbc_read_allowed(0x79b,read,pid));
    }
    int c=0;
    assert(lbc_temperature_c(45,&c) && c==5);
    assert(lbc_temperature_c(46,&c) && c==6);
    assert(lbc_temperature_c(0,&c) && c==-40);
    assert(lbc_temperature_c(100,&c) && c==60);
    assert(!lbc_temperature_c(101,&c));
    assert(!lbc_temperature_c(45,NULL));
    size_t n=build(d,0x04,6);
    assert(lbc_response_valid(d,n,0x04));
    d[2]=0x7f; assert(!lbc_response_valid(d,n,0x04));
    return 0;
}
