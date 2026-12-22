// SPDX-License-Identifier: MIT
#include "web_console.h"
#include "esp_ota_ops.h"
#include "esp_spiffs.h"
#include "mbedtls/sha256.h"
#include <stdio.h>
#include <string.h>

struct web_asset {
    const char *uri, *type;
    uint32_t offset, length;
    bool gzip;
};
#include "web_index.h"

#define BUNDLE "/www/resources.bin"
static bool ready;

// Verify the selected app's companion file in bounded memory. Release signing
// and OTA trial confirmation belong to the installer, outside this handler.
static bool matches_image(FILE *file)
{
    unsigned char buf[512], hash[32];
    mbedtls_sha256_context ctx;
    mbedtls_sha256_init(&ctx);
    bool ok = mbedtls_sha256_starts(&ctx, 0) == 0;
    size_t left = WEB_LENGTH;
    while (ok && left) {
        size_t n = left < sizeof buf ? left : sizeof buf;
        ok = fread(buf, 1, n, file) == n && !mbedtls_sha256_update(&ctx, buf, n);
        left -= n;
    }
    ok = ok && fgetc(file) == EOF && !ferror(file) &&
         !mbedtls_sha256_finish(&ctx, hash) && !memcmp(hash, web_digest, sizeof hash);
    mbedtls_sha256_free(&ctx);
    return ok;
}

esp_err_t betty_console_mount(void)
{
    if (ready) return ESP_OK;
    const esp_partition_t *running = esp_ota_get_running_partition();
    if (!running) return ESP_ERR_INVALID_STATE;
    const char *slot;
    switch (running->subtype) {
        case ESP_PARTITION_SUBTYPE_APP_OTA_0: slot = "www_0"; break;
        case ESP_PARTITION_SUBTYPE_APP_OTA_1: slot = "www_1"; break;
        default: return ESP_ERR_INVALID_STATE;
    }
    const esp_vfs_spiffs_conf_t fs = {
        .base_path = "/www", .partition_label = slot,
        .max_files = 2, .format_if_mount_failed = false,
    };
    esp_err_t rc = esp_vfs_spiffs_register(&fs);
    if (rc != ESP_OK) return rc;
    FILE *file = fopen(BUNDLE, "rb");
    ready = file && matches_image(file);
    if (file) fclose(file);
    if (!ready) {
        esp_vfs_spiffs_unregister(slot);
        return ESP_ERR_INVALID_CRC;
    }
    return ESP_OK;
}

static esp_err_t asset_get(httpd_req_t *req)
{
    const char *uri = req->uri;
    size_t len = strcspn(uri, "?");
    if (len == 1 && uri[0] == '/') {
        uri = "/index.html";
        len = strlen(uri);
    }
    const struct web_asset *item = NULL;
    for (size_t i = 0; i < sizeof assets / sizeof assets[0]; ++i) {
        if (strlen(assets[i].uri) == len && !memcmp(assets[i].uri, uri, len)) {
            item = &assets[i];
            break;
        }
    }
    if (!item) return httpd_resp_send_404(req);
    // The requested path is never passed to the filesystem.
    FILE *file = fopen(BUNDLE, "rb");
    if (!file) return httpd_resp_send_500(req);
    esp_err_t rc = fseek(file, (long)item->offset, SEEK_SET) ? ESP_FAIL : ESP_OK;
    if (rc == ESP_OK) rc = httpd_resp_set_type(req, item->type);
    if (rc == ESP_OK) rc = httpd_resp_set_hdr(req, "Cache-Control", "no-cache");
    if (rc == ESP_OK && item->gzip) rc = httpd_resp_set_hdr(req, "Content-Encoding", "gzip");
    char buf[768];
    size_t left = item->length;
    while (rc == ESP_OK && left) {
        size_t n = left < sizeof buf ? left : sizeof buf;
        if (fread(buf, 1, n, file) != n) { rc = ESP_FAIL; break; }
        rc = httpd_resp_send_chunk(req, buf, n);
        left -= n;
    }
    fclose(file);
    return rc == ESP_OK ? httpd_resp_send_chunk(req, NULL, 0) : rc;
}

esp_err_t betty_console_register(httpd_handle_t server)
{
    if (!server || !ready) return ESP_ERR_INVALID_STATE;
    const httpd_uri_t route = { .uri = "/*", .method = HTTP_GET, .handler = asset_get };
    return httpd_register_uri_handler(server, &route);
}
