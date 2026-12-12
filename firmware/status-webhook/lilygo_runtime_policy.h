// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stdint.h>
// Operator-supervised commissioning only, not validated ignition detection.
#define LILYGO_SESSION_US INT64_C(600000000)
#define LILYGO_REPLY_GRACE_US INT64_C(30000000)
static inline bool lilygo_session_valid(int64_t now,int64_t started,int64_t reply,bool fault) {
    if(fault || now<started || now-started>=LILYGO_SESSION_US) return false;
    int64_t last=reply>started?reply:started;
    return last<=now && now-last<LILYGO_REPLY_GRACE_US;
}
