# SPDX-License-Identifier: MIT
cmake_minimum_required(VERSION 3.16)
set(IDF_TARGET "esp32c5")
set(COMPONENTS main)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(betty_radio)
if(NOT IDF_VERSION_MAJOR EQUAL 5 OR NOT IDF_VERSION_MINOR EQUAL 5 OR NOT IDF_VERSION_PATCH EQUAL 1)
    message(FATAL_ERROR "BETTY radio targets ESP-IDF v5.5.1")
endif()

# Keep the previous console available when an OTA trial rolls back.
set(web_dir "${CMAKE_BINARY_DIR}/web")
idf_build_get_property(idf_python PYTHON)
add_custom_target(betty_web_assets
    COMMAND "${idf_python}" -B "${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/firmware/esp32/web_assets.py" "${web_dir}"
    BYPRODUCTS "${web_dir}/web_index.h" "${web_dir}/spiffs/resources.bin"
    VERBATIM)
idf_component_get_property(main_lib main COMPONENT_LIB)
add_dependencies(${main_lib} betty_web_assets)
foreach(slot www_0 www_1)
    partition_table_get_partition_info(bytes "--partition-name ${slot}" "size")
    if(NOT bytes EQUAL 0x50000)
        message(FATAL_ERROR "Expected a 320 KiB SPIFFS console per radio image")
    endif()
    spiffs_create_partition_image(${slot} "${web_dir}/spiffs" DEPENDS betty_web_assets)
endforeach()
