// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <stdbool.h>
#include "cJSON.h"
bool lilygo_diag_request_ok(void);
void lilygo_diag_stage(const char *stage);
void lilygo_diag_response(const char *response);
void lilygo_diag_json(cJSON *root);
