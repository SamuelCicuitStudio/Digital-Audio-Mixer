# SPDX-License-Identifier: MIT
cmake_minimum_required(VERSION 3.16)
set(IDF_TARGET "esp32c5")
set(COMPONENTS main)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(betty_radio)
if(NOT IDF_VERSION_MAJOR EQUAL 5 OR NOT IDF_VERSION_MINOR EQUAL 5 OR NOT IDF_VERSION_PATCH EQUAL 1)
    message(FATAL_ERROR "BETTY radio targets ESP-IDF v5.5.1")
endif()
