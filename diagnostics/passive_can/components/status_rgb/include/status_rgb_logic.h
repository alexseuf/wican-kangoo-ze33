// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stdint.h>

typedef struct { uint8_t r, g, b; } status_rgb_color_t;

// Chosen LILYGO colors; not a claim about original physical LED colors.
// Activity gets a short visible pulse, alternating with the base state.
static inline status_rgb_color_t status_rgb_color(bool power, bool connected,
                                                    bool recent_rx, uint32_t now_ms)
{
    if (!power) return (status_rgb_color_t){0,0,0};
    if (recent_rx && (now_ms % 200u) < 100u)
        return (status_rgb_color_t){24,24,0};
    if (connected) return (status_rgb_color_t){0,24,0};
    return (status_rgb_color_t){0,0,24};
}
