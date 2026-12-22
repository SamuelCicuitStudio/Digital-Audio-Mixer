// SPDX-License-Identifier: MIT
// Native harness. Compile this translation unit alone, without ESP-IDF.
#include <assert.h>
#include <stdbool.h>
#include <string.h>
#include <stdint.h>
typedef int esp_err_t;
typedef int nvs_handle_t;
typedef void *QueueHandle_t;
typedef void *TaskHandle_t;
typedef const char *esp_event_base_t;
static bool timeout;
#define xTaskNotifyGive(task) ((void)(task))
#define esp_event_handler_register(base,id,cb,task) ((void)(cb), ESP_OK)
#define pdMS_TO_TICKS(t) (t)
#define ulTaskNotifyTake(clear,delay) ((delay) && !timeout)
typedef struct { int nvs_enable; } wifi_init_config_t;
typedef struct {
    struct {
        uint8_t ssid[32], password[64], ssid_len, authmode, max_connection, channel;
    } ap;
} wifi_config_t;
enum { ESP_OK, ESP_ERR_INVALID_STATE, ESP_ERR_TIMEOUT, ESP_ERR_NO_MEM, ESP_ERR_NVS_NOT_FOUND,
       ESP_ERR_INVALID_ARG, NVS_READONLY, NVS_READWRITE, WIFI_AUTH_WPA2_PSK,
       WIFI_STORAGE_RAM, WIFI_MODE_AP, WIFI_IF_AP, pdTRUE, pdPASS, portMAX_DELAY };
#define WIFI_INIT_CONFIG_DEFAULT() (wifi_init_config_t){1}
static bool encrypted, missing, weak, no_custom, fail_start, factory_used;
static int resets, commits, starts, initialized;
static int nvs_open(const char *ns, int mode, int *h)
{
    bool factory = !strcmp(ns, "onboarding");
    assert(factory || !strcmp(ns, "network"));
    if (factory) assert(mode == NVS_READONLY);
    *h = factory ? 1 : 2;
    if ((factory && missing) || (!factory && no_custom && mode == NVS_READONLY))
        return ESP_ERR_NVS_NOT_FOUND;
    return ESP_OK;
}
static int nvs_get_str(int h, const char *key, char *out, size_t *size)
{
    const char *v = !strcmp(key, "ssid") ? (h == 1 ? "factory" : "custom") :
                    (weak ? "short" : "test-fixture");
    assert(strlen(v) < *size);
    *size = strlen(v) + 1;
    memcpy(out, v, *size);
    return ESP_OK;
}
static int nvs_erase_all(int h) { assert(h == 2 && factory_used); ++resets; return ESP_OK; }
static int nvs_commit(int h) { assert(h == 2); ++commits; return ESP_OK; }
static void nvs_close(int h) { assert(h == 1 || h == 2); }
static int esp_wifi_set_config(int iface, wifi_config_t *cfg)
{
    assert(iface == WIFI_IF_AP && cfg->ap.authmode == WIFI_AUTH_WPA2_PSK);
    factory_used = !strcmp((char *)cfg->ap.ssid, "factory");
    return ESP_OK;
}
static int esp_wifi_start(void) { ++starts; return fail_start ? ESP_ERR_INVALID_STATE : ESP_OK; }
static int esp_wifi_init(wifi_init_config_t *init) { assert(!init->nvs_enable); return ESP_OK; }
static int nvs_flash_init(void) { ++initialized; return ESP_OK; }
#define esp_flash_encryption_enabled() encrypted
#define esp_netif_init() ESP_OK
#define esp_event_loop_create_default() ESP_OK
#define esp_netif_create_default_wifi_ap() true
#define esp_wifi_set_storage(s) ((s) == WIFI_STORAGE_RAM ? ESP_OK : ESP_ERR_INVALID_STATE)
#define esp_wifi_stop() ESP_OK
#define esp_wifi_set_mode(m) ((m) == WIFI_MODE_AP ? ESP_OK : ESP_ERR_INVALID_STATE)
#define mbedtls_platform_zeroize(p,n) memset(p,0,n)
#define xQueueCreate(n,s) ((void *)1)
#define xQueueReceive(q,p,t) ((void)(p), 0)
#define xTaskCreate(f,...) ((void)(f), pdPASS)
#define vQueueDelete(q) ((void)(q))
#define xQueueSend(q,p,t) ((void)(p), pdTRUE)
#include "../main/recovery.c"

int main(void)
{
    assert(prepare() == ESP_ERR_INVALID_STATE && !initialized);
    encrypted = true;
#if CONFIG_NVS_ENCRYPTION
    assert(prepare() == ESP_OK && initialized == 1);
#else
    assert(prepare() == ESP_ERR_INVALID_STATE && !initialized);
#endif
    assert(recovery_poll(BTY_DEFAULTS) == BTY_SW1_FAILED);
    assert(recovery_start() && !recovery_poll(BTY_IDLE));
    assert(!recovery_poll(42));
    assert(recovery_poll(BTY_HOTSPOT) == BTY_HOTSPOT);
    assert(recovery_poll(BTY_IDLE) == BTY_HOTSPOT);
    atomic_store(&response, BTY_AP_STARTED);
    assert(recovery_poll(BTY_HOTSPOT) == BTY_AP_STARTED);
    assert(recovery_poll(BTY_DEFAULTS) == BTY_AP_STARTED);
    assert(!recovery_poll(BTY_IDLE));
    assert(apply(BTY_IDLE) == ESP_ERR_INVALID_ARG);
    missing = true;
    assert(apply(BTY_DEFAULTS) != ESP_OK && !starts && !resets);
    weak = true;
    assert(apply(BTY_HOTSPOT) != ESP_OK && !starts);
    weak = missing = false;
    assert(apply(BTY_HOTSPOT) == ESP_OK && !factory_used && !resets);
    no_custom = true;
    assert(apply(BTY_HOTSPOT) == ESP_OK && factory_used && !resets);
    fail_start = true;
    assert(apply(BTY_DEFAULTS) != ESP_OK && !resets);
    fail_start = false;
    assert(apply(BTY_DEFAULTS) == ESP_OK && resets == 1 && commits == 1);
    timeout = true;
    assert(apply(BTY_DEFAULTS) == ESP_ERR_TIMEOUT && resets == 1);
    timeout = false;
    assert(apply(BTY_DEFAULTS) == ESP_ERR_INVALID_STATE && resets == 1);
}
