# SPDX-License-Identifier: MIT
# Build only. Both images target the same internal flash independently.
cmake_minimum_required(VERSION 3.22)
find_program(BETTY_NM arm-none-eabi-nm REQUIRED)
find_program(BETTY_NINJA ninja REQUIRED)
set(project "${CMAKE_CURRENT_LIST_DIR}/BETTY")
if(NOT DEFINED OUT)
    set(OUT "${CMAKE_CURRENT_LIST_DIR}/build")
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
        if(symbols MATCHES " [Tt] HAL_PCD_Init[\r\n]")
            message(FATAL_ERROR "STM32 device-mode driver linked into the HOST image")
        endif()
        foreach(sym IN ITEMS HAL_GPIO_EXTI_Callback EXTI11_IRQHandler HAL_HCD_Init MX_USB_OTG_HS_HCD_Init
                MX_ADC2_Init MX_TIM4_Init betty_cooling_sample betty_supervise betty_watchdog_level
                betty_dc_sample betty_pd_observe betty_host_pd_observe betty_setup_sample betty_phy_service
                betty_wired_service betty_wired_ipv4 radio_service_tick c5_card_step c5_enable_step
                c5_cmd52 radio_step radio_decide betty_front_status
                  betty_live_probe betty_live_frame betty_live_reply betty_live_read_snapshot)
            if(NOT symbols MATCHES " T ${sym}[\r\n]")
                message(FATAL_ERROR "Missing strong symbol ${sym} in application")
            endif()
        endforeach()
    endif()
    message(STATUS "Verified BETTY_${image}.elf. Build only.")
endforeach()
