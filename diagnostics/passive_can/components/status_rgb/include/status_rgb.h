// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"

// Single owner task only; upstream integration must aggregate connection
// and receive events before invoking this API. Never call from an ISR.
esp_err_t status_rgb_init(void);
esp_err_t status_rgb_update(bool power, bool connected, bool recent_rx, uint32_t now_ms);
