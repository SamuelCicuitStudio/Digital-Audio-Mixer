// SPDX-License-Identifier: MIT
// BETTY ESP32-C5 transport bring-up. Advertise protocol presence only.
// No radio credentials, remote write permissions or output commands.
#include "sdkconfig.h"
#include "web_console.h"
#include "esp_log.h"
#include "../../../protocol/radio_status.h"

// Local inspection only. The radio never submits transport decisions.
static volatile enum betty_lamp supervisor_indication;
// Latest physical event for inspection until the network manager consumes it.
static volatile enum betty_sw1 physical_request;
#include "driver/sdio_slave.h"
#include "esp_err.h"
#include "esp_idf_version.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/sdio_slave_pins.h"

#if ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5, 5, 1) || !CONFIG_IDF_TARGET_ESP32C5
#error "Use ESP-IDF v5.5.1 and esp32c5"
#endif
// Reject a cached development configuration for the wrong module or a single slot.
#if !CONFIG_ESPTOOLPY_FLASHSIZE_4MB || !CONFIG_PARTITION_TABLE_CUSTOM || !CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE
#error "Use the C1 4 MiB module settings and the two rollback-capable application slots"
#endif
_Static_assert(SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_CLK == 9 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_CMD == 10 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D0 == 8 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D1 == 7 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D2 == 14 &&
               SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_D3 == 13, "Review MAIN U3 SDIO wiring");

void app_main(void)
{
    // No auto-format and no network listeners here. A bad console must not
    // disable the supervisor heartbeat or prevent wired recovery.
    if (betty_console_mount() != ESP_OK)
        ESP_LOGW("BETTY", "Web assets unavailable for this OTA slot");
    sdio_slave_config_t link = {
        .timing = SDIO_SLAVE_TIMING_NSEND_PSAMPLE,
        .sending_mode = SDIO_SLAVE_SEND_PACKET,
        .send_queue_size = 2,
        .recv_buffer_size = 256,
    };
    ESP_ERROR_CHECK(sdio_slave_initialize(&link));
    ESP_ERROR_CHECK(sdio_slave_start());
    // Host reads shared registers by CMD52. Never trust this as authorization.
    const uint8_t ident[] = BTY_RADIO_IDENT;
    // Publish the first magic byte last. A host must also observe a changing
    // counter before treating this transport as present.
    ESP_ERROR_CHECK(sdio_slave_write_reg(0, 0));
    ESP_ERROR_CHECK(sdio_slave_write_reg(BTY_BEAT, 0));
    ESP_ERROR_CHECK(sdio_slave_write_reg(BTY_SEQUENCE, 0));
    ESP_ERROR_CHECK(sdio_slave_write_reg(BTY_SW1_REQUEST, BTY_IDLE));
    ESP_ERROR_CHECK(sdio_slave_write_reg(BTY_SW1_RECEIPT, BTY_IDLE));
    uint8_t receipt = BTY_IDLE;
    struct betty_lamp_reader reader = {0};
    for (unsigned i = 1; i < sizeof ident; ++i)
        ESP_ERROR_CHECK(sdio_slave_write_reg(i, ident[i]));
    ESP_ERROR_CHECK(sdio_slave_write_reg(0, ident[0]));
    uint8_t beat = 0;
    for (;;) {
        ESP_ERROR_CHECK(sdio_slave_write_reg(BTY_BEAT, ++beat));
        uint8_t payload[4];
        for (int i = 0; i < 4; ++i)
            payload[i] = sdio_slave_read_reg(BTY_SEQUENCE+i);
        supervisor_indication = betty_lamp_poll(&reader, payload, sdio_slave_read_reg(BTY_SEQUENCE));
        enum betty_sw1 event = betty_sw1_receive(&receipt, sdio_slave_read_reg(BTY_SW1_REQUEST));
        if (event != BTY_IDLE) physical_request = event;
        ESP_ERROR_CHECK(sdio_slave_write_reg(BTY_SW1_RECEIPT, receipt));
        vTaskDelay(pdMS_TO_TICKS(250));
    }
}
