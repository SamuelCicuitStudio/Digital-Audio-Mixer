# SPDX-License-Identifier: MIT
# Share exactly one generated schema between the STM32 and ESP32 control endpoints.
function(betty_control_wire target)
    set(root "${CMAKE_CURRENT_FUNCTION_LIST_DIR}")
    set(pb "${root}/../third_party/nanopb")
    target_include_directories(${target} PRIVATE "${root}" "${root}/generated" "${pb}")
    target_sources(${target} PRIVATE "${root}/control_wire.c" "${root}/generated/control_v1.pb.c"
        "${pb}/pb_common.c" "${pb}/pb_decode.c" "${pb}/pb_encode.c")
endfunction()
