// SPDX-License-Identifier: MIT
#include "recovery.h"
#ifdef ESP_PLATFORM
#include "esp_event.h"
#include "esp_flash_encrypt.h"
#include "esp_wifi.h"
#include "esp_netif.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include "mbedtls/platform_util.h"
#include "nvs_flash.h"
#endif
#include <string.h>
#include <stdatomic.h>

static QueueHandle_t events;
static atomic_uint response;

static void ap_started(void *task, esp_event_base_t base, int32_t id, void *data)
{
    (void)base;
    (void)id;
    (void)data;
    xTaskNotifyGive((TaskHandle_t)task);
}

// A per-unit factory profile is never stored in the resettable namespace.
static esp_err_t profile(const char *name, wifi_config_t *config)
{
    nvs_handle_t h;
    esp_err_t err = nvs_open(name, NVS_READONLY, &h);
    if (err != ESP_OK) return err;
    size_t sn = sizeof config->ap.ssid, pn = sizeof config->ap.password;
    err = nvs_get_str(h, "ssid", (char *)config->ap.ssid, &sn);
    if (err == ESP_OK) err = nvs_get_str(h, "password", (char *)config->ap.password, &pn);
    nvs_close(h);
    if (err != ESP_OK) return err;
    if (sn < 2 || pn < 9) return ESP_ERR_INVALID_ARG;
    config->ap.ssid_len = sn - 1;
    config->ap.authmode = WIFI_AUTH_WPA2_PSK;
    config->ap.max_connection = 4;
    config->ap.channel = 1;
    return ESP_OK;
}

static esp_err_t reset_network(void)
{
    nvs_handle_t h;
    esp_err_t err = nvs_open("network", NVS_READWRITE, &h);
    if (err != ESP_OK) return err;
    err = nvs_erase_all(h);
    if (err == ESP_OK) err = nvs_commit(h);
    nvs_close(h);
    return err;
}

static esp_err_t prepare(void)
{
    // Never initialize plain NVS or auto-erase an incompatible partition.
#if !CONFIG_NVS_ENCRYPTION
    return ESP_ERR_INVALID_STATE;
#endif
    if (!esp_flash_encryption_enabled()) return ESP_ERR_INVALID_STATE;
    esp_err_t err = nvs_flash_init();
    if (err == ESP_OK) err = esp_netif_init();
    if (err == ESP_OK) err = esp_event_loop_create_default();
    if (err != ESP_OK) return err;
    if (!esp_netif_create_default_wifi_ap()) return ESP_ERR_NO_MEM;
    err = esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_AP_START, ap_started,
                                     xTaskGetCurrentTaskHandle());
    if (err != ESP_OK) return err;
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    init.nvs_enable = 0;
    err = esp_wifi_init(&init);
    return err == ESP_OK ? esp_wifi_set_storage(WIFI_STORAGE_RAM) : err;
}

static esp_err_t apply(enum betty_sw1 event)
{
    if (event != BTY_HOTSPOT && event != BTY_DEFAULTS) return ESP_ERR_INVALID_ARG;
    static bool started;
    // A late AP_START following a timeout must never authorize a later reset.
    static bool uncertain;
    if (uncertain) return ESP_ERR_INVALID_STATE;
    wifi_config_t config = {0};
    esp_err_t err = ESP_ERR_NVS_NOT_FOUND;
    if (event == BTY_HOTSPOT) err = profile("network", &config);
    if (err == ESP_ERR_NVS_NOT_FOUND) {
        mbedtls_platform_zeroize(&config, sizeof config);
        err = profile("onboarding", &config);
    }
    if (err == ESP_OK && started) {
        err = esp_wifi_stop();
        if (err == ESP_OK) started = false;
    }
    if (err == ESP_OK) err = esp_wifi_set_mode(WIFI_MODE_AP);
    if (err == ESP_OK) err = esp_wifi_set_config(WIFI_IF_AP, &config);
    mbedtls_platform_zeroize(&config, sizeof config);
    if (err == ESP_OK) {
        (void)ulTaskNotifyTake(pdTRUE, 0);
        err = esp_wifi_start();
    }
    if (err != ESP_OK) return err;
    if (!ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(2000))) {
        uncertain = true;
        (void)esp_wifi_stop();
        return ESP_ERR_TIMEOUT;
    }
    started = true;
    return event == BTY_DEFAULTS ? reset_network() : ESP_OK;
}

static void worker(void *unused)
{
    (void)unused;
    enum betty_sw1 event;
    bool initialized = false;
    esp_err_t ready = ESP_ERR_INVALID_STATE;
    for (;;) {
        if (xQueueReceive(events, &event, portMAX_DELAY) != pdTRUE) continue;
        if (!initialized) {
            ready = prepare();
            initialized = true;
        }
        esp_err_t result = ready == ESP_OK ? apply(event) : ready;
        atomic_store(&response, result != ESP_OK ? BTY_SW1_FAILED :
                     event == BTY_DEFAULTS ? BTY_DEFAULTS_APPLIED : BTY_AP_STARTED);
    }
}

bool recovery_start(void)
{
    events = xQueueCreate(1, sizeof(enum betty_sw1));
    if (!events) return false;
    if (xTaskCreate(worker, "sw1", 5120, NULL, 2, NULL) == pdPASS) return true;
    vQueueDelete(events);
    events = NULL;
    return false;
}

uint8_t recovery_poll(uint8_t request)
{
    uint8_t current = atomic_load(&response);
    // Keep a timed-out request busy until the worker is actually finished.
    if (betty_sw1_valid(current)) return current;
    if (!request) {
        atomic_store(&response, BTY_IDLE);
        return BTY_IDLE;
    }
    if (current || !betty_sw1_valid(request)) return current;
    enum betty_sw1 event = (enum betty_sw1)request;
    atomic_store(&response, request);
    if (!events || xQueueSend(events, &event, 0) != pdTRUE)
        atomic_store(&response, BTY_SW1_FAILED);
    return atomic_load(&response);
}
