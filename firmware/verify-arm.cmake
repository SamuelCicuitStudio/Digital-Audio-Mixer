# SPDX-License-Identifier: MIT
# Build only. Both images target the same internal flash independently.
cmake_minimum_required(VERSION 3.22)
find_program(BETTY_NM arm-none-eabi-nm REQUIRED)
find_program(BETTY_NINJA ninja REQUIRED)
set(project "${CMAKE_CURRENT_LIST_DIR}/stm32/BETTY")
if(NOT DEFINED OUT)
    set(OUT "${CMAKE_CURRENT_LIST_DIR}/../fpga/build/arm-review")
endif()
foreach(image IN ITEMS Boot Appli)
    set(build "${OUT}/${image}")
    execute_process(
        COMMAND "${CMAKE_COMMAND}" -G Ninja -S "${project}/${image}" -B "${build}"
                "-DCMAKE_MAKE_PROGRAM=${BETTY_NINJA}" -DCMAKE_BUILD_TYPE=Debug
                "-DCMAKE_TOOLCHAIN_FILE=${project}/gcc-arm-none-eabi.cmake"
        COMMAND_ERROR_IS_FATAL ANY)
    execute_process(COMMAND "${CMAKE_COMMAND}" --build "${build}" --parallel 1
                    COMMAND_ERROR_IS_FATAL ANY)
    execute_process(COMMAND "${BETTY_NM}" --defined-only "${build}/BETTY_${image}.elf"
                    OUTPUT_VARIABLE symbols COMMAND_ERROR_IS_FATAL ANY)
    if(symbols MATCHES " [Tt] HAL_FLASHEx_OBProgram[\r\n]")
        message(FATAL_ERROR "Option-byte programming is linked into ${image}")
    endif()
    if(image STREQUAL "Appli")
        foreach(sym IN ITEMS HAL_GPIO_EXTI_Callback EXTI11_IRQHandler
                MX_ADC2_Init MX_TIM4_Init betty_cooling_sample betty_supervise
                betty_dc_sample betty_setup_sample betty_c1_probe
                betty_live_probe betty_live_frame betty_live_reply)
            if(NOT symbols MATCHES " T ${sym}[\r\n]")
                message(FATAL_ERROR "Missing strong symbol ${sym} in application")
            endif()
        endforeach()
    endif()
    message(STATUS "Verified BETTY_${image}.elf. Build only.")
endforeach()
