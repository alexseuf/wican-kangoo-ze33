// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "esp_err.h"
#include "cJSON.h"
bool lilygo_runtime_ready(void);
bool lilygo_maintenance_requested(void);
bool lilygo_can_ota_stopped(void);
esp_err_t lilygo_can_ota_prepare(void);
void lilygo_runtime_boot_ready(void);
bool lilygo_polling_healthy(int64_t start_us);
void lilygo_polling_json(cJSON *root);
