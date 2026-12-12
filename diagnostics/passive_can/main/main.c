// SPDX-License-Identifier: GPL-3.0-only
#include <stdio.h>
#include <inttypes.h>
#include "driver/gpio.h"
#include "driver/twai.h"
#include "esp_err.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"

void app_main(void) {
    // Candidate board mapping; GPIO16 deliberately untouched.
    ESP_ERROR_CHECK(gpio_set_direction(GPIO_NUM_23, GPIO_MODE_OUTPUT));
    ESP_ERROR_CHECK(gpio_set_level(GPIO_NUM_23, 0));
    twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT(GPIO_NUM_27, GPIO_NUM_26, TWAI_MODE_LISTEN_ONLY);
    g.tx_queue_len = 0;
    g.rx_queue_len = 64;
    twai_timing_config_t t = TWAI_TIMING_CONFIG_500KBITS();
    twai_filter_config_t f = TWAI_FILTER_CONFIG_ACCEPT_ALL();
    ESP_ERROR_CHECK(twai_driver_install(&g, &t, &f));
    ESP_ERROR_CHECK(twai_start());
    puts("LISTEN_ONLY 500000; no ACK or transmit");
    int64_t last = esp_timer_get_time();
    while (1) {
        twai_message_t msg;
        if (twai_receive(&msg, pdMS_TO_TICKS(100)) == ESP_OK) {
            printf("%" PRId64 ",%s,%08" PRIX32 ",%u,%u,", esp_timer_get_time(), msg.extd ? "EXT" : "STD", msg.identifier, (unsigned)msg.data_length_code, (unsigned)msg.rtr);
            if (!msg.rtr) {
                for (unsigned i=0; i<msg.data_length_code && i<8; ++i) printf("%02X", (unsigned)msg.data[i]);
            }
            puts("");
        }
        int64_t now = esp_timer_get_time();
        if (now-last >= 5000000) {
            twai_status_info_t s;
            if (twai_get_status_info(&s)==ESP_OK) {
                printf("STATUS state=%d rx_missed=%" PRIu32 " rx_overrun=%" PRIu32 " bus_errors=%" PRIu32 "\n", (int)s.state, s.rx_missed_count, s.rx_overrun_count, s.bus_error_count);
            }
            last=now;
        }
    }
}
