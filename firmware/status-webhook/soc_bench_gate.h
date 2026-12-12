// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stddef.h>

#define SOC_BENCH_COMMAND "BENCH SOC ONCE"
typedef struct {
    size_t pos;
    bool bad, consumed;
} soc_bench_gate_t;

// A complete, exact line is required. Invalid/overflow lines are discarded.
// No persisted setting, remote input, or second successful trigger per boot.
static inline bool soc_bench_gate_feed(soc_bench_gate_t *s, unsigned char c)
{
    static const char cmd[] = SOC_BENCH_COMMAND;
    if (s->consumed) return false;
    if (c=='\r' || c=='\n') {
        bool ok=!s->bad && s->pos==sizeof(cmd)-1;
        s->pos=0;
        s->bad=false;
        if (ok) s->consumed=true;
        return ok;
    }
    if (s->bad || s->pos>=sizeof(cmd)-1 || c!=(unsigned char)cmd[s->pos])
        s->bad=true;
    else
        ++s->pos;
    return false;
}
