// SPDX-License-Identifier: GPL-3.0-only
#include "freertos/FreeRTOS.h"
#include "driver/twai.h"
#include "esp_timer.h"
#include "kangoo_soc.h"
static portMUX_TYPE soc_lock=portMUX_INITIALIZER_UNLOCKED;
static kangoo_soc_t soc;
void lilygo_soc_rx(const twai_message_t *frame)
{
    if (frame->identifier!=KANGOO_SOC_REQUEST_ID && frame->identifier!=KANGOO_SOC_RESPONSE_ID) return;
    int64_t now=esp_timer_get_time();
    portENTER_CRITICAL(&soc_lock);
    kangoo_soc_observe(&soc,frame->identifier,frame->extd,frame->rtr,
                       frame->data,frame->data_length_code,now);
    portEXIT_CRITICAL(&soc_lock);
}
kangoo_soc_t lilygo_soc_snapshot(void)
{
    portENTER_CRITICAL(&soc_lock);
    kangoo_soc_t snapshot=soc;
    portEXIT_CRITICAL(&soc_lock);
    return snapshot;
}
