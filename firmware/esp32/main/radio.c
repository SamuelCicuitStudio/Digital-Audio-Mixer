// SPDX-License-Identifier: MIT
// BETTY ESP32-C5 transport bring-up. Advertise protocol presence only.
// No radio credentials, remote write permissions or output commands.
#include "driver/sdio_slave.h"
#include "esp_err.h"
#include "esp_idf_version.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/sdio_slave_pins.h"

#if ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5, 5, 1) || !CONFIG_IDF_TARGET_ESP32C5
#error "Use ESP-IDF v5.5.1 and esp32c5"
#endif
_Static_assert(SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_CLK == 9 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_CMD == 10 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D0 == 8 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D1 == 7 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D2 == 14 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D3 == 13, "Review MAIN U3 SDIO wiring");

void app_main(void)
{
    sdio_slave_config_t link = {
        .timing = SDIO_SLAVE_TIMING_NSEND_PSAMPLE,
        .sending_mode = SDIO_SLAVE_SEND_PACKET,
        .send_queue_size = 2,
        .recv_buffer_size = 256,
    };
    ESP_ERROR_CHECK(sdio_slave_initialize(&link));
    ESP_ERROR_CHECK(sdio_slave_start());
    // Host reads shared registers by CMD52. Never trust this as authorization.
    const uint8_t ident[] = {'B','T','Y',1,0};
    for (unsigned i = 0; i < sizeof ident; ++i)
        ESP_ERROR_CHECK(sdio_slave_write_reg(i, ident[i]));
    uint8_t beat = 0;
    for (;;) {
        ESP_ERROR_CHECK(sdio_slave_write_reg(5, ++beat));
        vTaskDelay(pdMS_TO_TICKS(250));
    }
}
