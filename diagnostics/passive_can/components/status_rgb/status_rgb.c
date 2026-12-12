// SPDX-License-Identifier: GPL-3.0-only
#include "status_rgb.h"
#include "status_rgb_logic.h"
#include "driver/rmt_tx.h"
#include "driver/rmt_encoder.h"

static rmt_channel_handle_t tx;
static rmt_encoder_handle_t encoder;
static bool ready, have_color;
static status_rgb_color_t previous;
// Keep data valid even on an RMT wait failure.
static rmt_symbol_word_t symbols[25];

esp_err_t status_rgb_init(void)
{
    if (ready) return ESP_OK;
    rmt_tx_channel_config_t cfg = {
        .gpio_num = 4,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10000000,
        .mem_block_symbols = 64,
        .trans_queue_depth = 1,
    };
    esp_err_t e = rmt_new_tx_channel(&cfg, &tx);
    if (e != ESP_OK) return e;
    rmt_copy_encoder_config_t copy_cfg = {0};
    e = rmt_new_copy_encoder(&copy_cfg, &encoder);
    if (e != ESP_OK) { rmt_del_channel(tx); return e; }
    e = rmt_enable(tx);
    if (e != ESP_OK) { rmt_del_encoder(encoder); rmt_del_channel(tx); return e; }
    ready = true;
    return ESP_OK;
}

esp_err_t status_rgb_update(bool power, bool connected, bool recent_rx, uint32_t now_ms)
{
    if (!ready) return ESP_ERR_INVALID_STATE;
    status_rgb_color_t c = status_rgb_color(power, connected, recent_rx, now_ms);
    if (have_color && c.r == previous.r && c.g == previous.g && c.b == previous.b)
        return ESP_OK;
    // WS2812B uses GRB, MSB first. 10 MHz => 100 ns per tick.
    const uint8_t grb[3] = {c.g, c.r, c.b};
    unsigned k = 0;
    for (unsigned j = 0; j < 3; j++) {
        for (int bit = 7; bit >= 0; bit--) {
            bool one = (grb[j] >> bit) & 1;
            symbols[k++] = (rmt_symbol_word_t){
                .level0 = 1, .duration0 = one ? 8 : 4,
                .level1 = 0, .duration1 = one ? 5 : 9,
            };
        }
    }
    // 300 us low reset interval; both halves low.
    symbols[24] = (rmt_symbol_word_t){
        .level0 = 0, .duration0 = 1500, .level1 = 0, .duration1 = 1500,
    };
    rmt_transmit_config_t cfg = {.loop_count = 0};
    esp_err_t e = rmt_transmit(tx, encoder, symbols, sizeof(symbols), &cfg);
    if (e == ESP_OK) e = rmt_tx_wait_all_done(tx, 20);
    if (e != ESP_OK) {
        ready = false; // no retry or buffer reuse after a hardware error
        return e;
    }
    previous = c;
    have_color = true;
    return ESP_OK;
}
