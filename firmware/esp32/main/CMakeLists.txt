# SPDX-License-Identifier: MIT
idf_component_register(SRCS "radio.c" "web_console.c" "recovery.c" INCLUDE_DIRS "."
    PRIV_REQUIRES esp_driver_sdio spiffs app_update mbedtls esp_http_server
                  esp_wifi esp_event esp_netif nvs_flash bootloader_support)
target_include_directories(${COMPONENT_LIB} PRIVATE "${CMAKE_BINARY_DIR}/web")
include("${CMAKE_CURRENT_LIST_DIR}/../../../protocol/control-wire.cmake")
betty_control_wire(${COMPONENT_LIB})
