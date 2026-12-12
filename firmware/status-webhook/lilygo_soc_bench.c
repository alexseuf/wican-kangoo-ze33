// SPDX-License-Identifier: GPL-3.0-only
// Build-specific USB bench transport. No network, generic CAN TX or periodic polling.
#if defined(LILYGO_SOC_BENCH) && LILYGO_SOC_BENCH
#include <stdio.h>
#include <inttypes.h>
#include "driver/gpio.h"
#include "driver/twai.h"
#include "driver/uart.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_timer.h"
#include "esp_err.h"
#include "kangoo_soc.h"
#include "soc_bench_gate.h"

static void close_driver(void)
{
    ESP_ERROR_CHECK(twai_stop());
    ESP_ERROR_CHECK(twai_driver_uninstall());
}
static bool open_driver(twai_mode_t mode)
{
    twai_general_config_t g=TWAI_GENERAL_CONFIG_DEFAULT(GPIO_NUM_27,GPIO_NUM_26,mode);
    g.tx_queue_len=0;
    g.rx_queue_len=32;
    g.alerts_enabled=TWAI_ALERT_TX_SUCCESS|TWAI_ALERT_TX_FAILED|
        TWAI_ALERT_BUS_ERROR|TWAI_ALERT_BUS_OFF|TWAI_ALERT_ERR_PASS|
        TWAI_ALERT_RX_QUEUE_FULL;
    twai_timing_config_t t=TWAI_TIMING_CONFIG_500KBITS();
    twai_filter_config_t f=TWAI_FILTER_CONFIG_ACCEPT_ALL();
    if (twai_driver_install(&g,&t,&f)!=ESP_OK) return false;
    if (twai_start()!=ESP_OK) {
        ESP_ERROR_CHECK(twai_driver_uninstall());
        return false;
    }
    return true;
}
static bool clean_bus(void)
{
    twai_status_info_t s={0};
    return twai_get_status_info(&s)==ESP_OK && s.state==TWAI_STATE_RUNNING &&
        !s.bus_error_count && !s.tx_failed_count && !s.rx_missed_count &&
        !s.rx_overrun_count && !s.tx_error_counter && !s.rx_error_counter;
}
static void run_one(void)
{
    // Reject a live/busy bus. This is a conservative isolated-fixture preflight,
    // not proof that the hardware is disconnected from a vehicle.
    if (!open_driver(TWAI_MODE_LISTEN_ONLY)) {
        puts("BENCH ABORT passive init"); return;
    }
    twai_message_t rx={0};
    esp_err_t read=twai_receive(&rx,pdMS_TO_TICKS(250));
    bool quiet=read==ESP_ERR_TIMEOUT && clean_bus();
    close_driver();
    if (!quiet) { puts("BENCH ABORT bus not quiet"); return; }
    if (!open_driver(TWAI_MODE_NORMAL)) {
        puts("BENCH ABORT normal init"); return;
    }

    // One fixed read-only physical request, single-shot, no automatic retry.
    // Response addressing is a candidate until isolated bench and vehicle checks.
    twai_message_t tx={
        .identifier=KANGOO_SOC_REQUEST_ID, .data_length_code=8, .ss=1,
        .data={0x03,0x22,0x20,0x02,0,0,0,0}
    };
    kangoo_soc_t value={0};
    int64_t start=esp_timer_get_time();
    kangoo_soc_observe(&value,tx.identifier,false,false,tx.data,8,start);
    bool sent=false, bad=false;
    const char *reason="timeout";
    if (twai_transmit(&tx,0)!=ESP_OK) {
        bad=true;
        reason="TX rejected";
    }
    while (!bad && esp_timer_get_time()-start<KANGOO_SOC_TIMEOUT_US) {
        uint32_t alerts=0;
        if (twai_read_alerts(&alerts,0)==ESP_OK) {
            if (alerts&TWAI_ALERT_TX_SUCCESS) sent=true;
            if (alerts&(TWAI_ALERT_TX_FAILED|TWAI_ALERT_BUS_ERROR|TWAI_ALERT_BUS_OFF|
                       TWAI_ALERT_ERR_PASS|TWAI_ALERT_RX_QUEUE_FULL)) {
                bad=true; reason="CAN error"; break;
            }
        }
        if (!clean_bus()) { bad=true; reason="CAN counters"; break; }
        esp_err_t result=twai_receive(&rx,pdMS_TO_TICKS(5));
        if (result==ESP_OK) {
            if (rx.extd || rx.rtr || rx.identifier!=KANGOO_SOC_RESPONSE_ID || !value.pending) {
                bad=true; reason="unexpected frame"; break;
            }
            kangoo_soc_observe(&value,rx.identifier,rx.extd,rx.rtr,
                               rx.data,rx.data_length_code,esp_timer_get_time());
            if (!value.valid) { bad=true; reason="invalid response"; break; }
        } else if (result!=ESP_ERR_TIMEOUT) {
            bad=true; reason="RX error"; break;
        }
        if (sent && value.valid) { reason="ok"; break; }
    }
    // Leave NORMAL mode immediately on all paths; no TX-capable driver remains.
    // A fatal driver teardown failure resets the MCU, which requires a new
    // physical serial authorization and never auto-retries.
    close_driver();
    if (!bad && sent && value.valid && reason[0]=='o')
        printf("BENCH SOC=%u.%02u %% (fixture only)\n",
               (unsigned)value.hundredths/100,(unsigned)value.hundredths%100);
    else
        printf("BENCH ABORT %s\n",reason);
    puts("BENCH consumed; returning to standard passive WiCAN");
}

void lilygo_soc_bench_boot(void)
{
    // Before any Wi-Fi, MQTT, web, CAN RX or CAN TX tasks are started.
    // The existing board GPIO setup is complete. USB UART0 only.
    if (uart_driver_install(UART_NUM_0,256,0,0,NULL,0)!=ESP_OK) {
        puts("BENCH UART unavailable; passive startup"); return;
    }
    uart_flush_input(UART_NUM_0);
    puts("ISOLATED CAN BENCH ONLY: send BENCH SOC ONCE within 10 seconds");
    soc_bench_gate_t gate={0};
    int64_t deadline=esp_timer_get_time()+10000000;
    while (esp_timer_get_time()<deadline) {
        uint8_t c=0;
        int n=uart_read_bytes(UART_NUM_0,&c,1,pdMS_TO_TICKS(10));
        if (n==1 && soc_bench_gate_feed(&gate,c)) {
            run_one(); break;
        }
        if (n<0) break;
    }
    ESP_ERROR_CHECK(uart_driver_delete(UART_NUM_0));
    puts("BENCH window closed; passive startup");
}
#endif
