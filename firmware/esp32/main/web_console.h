// SPDX-License-Identifier: MIT
#pragma once
#include "esp_http_server.h"

esp_err_t betty_console_mount(void);
// Register after API routes on the owner's server, with httpd_uri_match_wildcard.
esp_err_t betty_console_register(httpd_handle_t server);
