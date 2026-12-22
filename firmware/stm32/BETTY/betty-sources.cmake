# CubeMX's code-only export splits peripherals without refreshing mx-generated.cmake.
# A full CMake regeneration already lists them. Compile each source exactly once.
function(betty_add_generated target)
    get_target_property(existing ${target} SOURCES)
    foreach(source IN LISTS ARGN)
        get_filename_component(name "${source}" NAME)
        if(NOT ";${existing};" MATCHES "[/;]${name};")
            target_sources(${target} PRIVATE "${source}")
        endif()
    endforeach()
endfunction()

set(hal_dir "${CMAKE_CURRENT_LIST_DIR}/Drivers/STM32H7RSxx_HAL_Driver/Src")
betty_add_generated(${CMAKE_PROJECT_NAME} Src/gpio.c)
if(CMAKE_CURRENT_SOURCE_DIR MATCHES "/Boot$")
    set(u88_dir "${CMAKE_CURRENT_LIST_DIR}/../Drivers/W25Q512JV")
    target_include_directories(${CMAKE_PROJECT_NAME} PRIVATE "${u88_dir}")
    target_sources(${CMAKE_PROJECT_NAME} PRIVATE "${u88_dir}/w25q512.c")
    betty_add_generated(${CMAKE_PROJECT_NAME} Src/xspi.c)
    betty_add_generated(STM32_Drivers "${hal_dir}/stm32h7rsxx_hal_xspi.c")
else()
    betty_add_generated(${CMAKE_PROJECT_NAME} Src/adc.c Src/flash.c Src/i2c.c
        Src/sai.c Src/sdmmc.c Src/spi.c Src/tim.c Src/usb_otg.c)
    foreach(module adc adc_ex i2c i2c_ex tim tim_ex)
        betty_add_generated(STM32_Drivers "${hal_dir}/stm32h7rsxx_hal_${module}.c")
    endforeach()
    # Keep the supervisor at -O0 in Debug. Limit optimization to vendor
    # bus and peripheral clock code so the application still fits in flash.
    set_property(SOURCE "${hal_dir}/stm32h7rsxx_hal_i2c.c" "${hal_dir}/stm32h7rsxx_hal_sdio.c"
        "${hal_dir}/stm32h7rsxx_ll_sdmmc.c"
        "${hal_dir}/stm32h7rsxx_hal_rcc_ex.c"
        TARGET_DIRECTORY STM32_Drivers APPEND PROPERTY COMPILE_OPTIONS "$<$<CONFIG:Debug>:-Os>")
    include("${CMAKE_CURRENT_LIST_DIR}/../../../protocol/control-wire.cmake")
    betty_control_wire(${CMAKE_PROJECT_NAME})
    set(services "${CMAKE_CURRENT_LIST_DIR}/../Services")
    set(policy "${CMAKE_CURRENT_LIST_DIR}/../Policy")
    set(drivers "${CMAKE_CURRENT_LIST_DIR}/../Drivers")
    set_property(SOURCE "${hal_dir}/stm32h7rsxx_ll_sdmmc.c"
        TARGET_DIRECTORY STM32_Drivers APPEND PROPERTY COMPILE_OPTIONS
        "-include" "${drivers}/ESP32C5/sdmmc_timeout.h")
    target_include_directories(${CMAKE_PROJECT_NAME} PRIVATE "${policy}" "${drivers}" "${services}")
    foreach(device FPGA DP83867 TPS25751 TCA9535 PGA2500 Cirrus Cooling)
        target_include_directories(${CMAKE_PROJECT_NAME} PRIVATE "${drivers}/${device}")
    endforeach()
    target_sources(${CMAKE_PROJECT_NAME} PRIVATE
        "${drivers}/ESP32C5/c5_sdio.c" "${services}/radio_status_service.c"
        "${drivers}/FX3/fx_target.c"
        "${drivers}/Cooling/cooling_hal.c"
        "${drivers}/Level/level_adc.c"
        "${drivers}/Cirrus/cirrus.c" "${drivers}/Cirrus/cirrus_hal.c"
        "${drivers}/FPGA/live_spi.c" "${drivers}/FPGA/fpga_hal.c"
        "${drivers}/DP83867/phy.c" "${drivers}/TPS25751/tps25751.c" "${drivers}/TPS25751/snapshot.c"
        "${drivers}/TCA9535/tca9535.c" "${drivers}/PGA2500/pga2500.c"
        "${drivers}/PGA2500/pga2500_hal.c" "${policy}/front_status.c")
    target_sources(${CMAKE_PROJECT_NAME} PRIVATE "${policy}/power_policy.c"
        "${policy}/radio_recovery.c"
        "${services}/pd_monitor.c"
        "${policy}/cooling.c" "${policy}/update.c" "${services}/wav.c" "${policy}/control.c"
        "${policy}/computer_audio.c" "${services}/fx_supervisor_service.c" "${services}/wired.c" "${services}/usb_audio.c")
    # Fail linking if regeneration restores a live option-byte programming call.
    target_link_options(${CMAKE_PROJECT_NAME} PRIVATE "-Wl,--wrap=HAL_FLASHEx_OBProgram")
endif()
