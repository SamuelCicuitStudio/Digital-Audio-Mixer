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
    betty_add_generated(${CMAKE_PROJECT_NAME} Src/xspi.c)
    betty_add_generated(STM32_Drivers "${hal_dir}/stm32h7rsxx_hal_xspi.c")
else()
    betty_add_generated(${CMAKE_PROJECT_NAME} Src/adc.c Src/flash.c Src/i2c.c
        Src/sai.c Src/sdmmc.c Src/spi.c Src/tim.c Src/usb_otg.c)
    foreach(module adc adc_ex i2c i2c_ex tim tim_ex)
        betty_add_generated(STM32_Drivers "${hal_dir}/stm32h7rsxx_hal_${module}.c")
    endforeach()
    include("${CMAKE_CURRENT_LIST_DIR}/../../../protocol/control-wire.cmake")
    betty_control_wire(${CMAKE_PROJECT_NAME})
    set(policy "${CMAKE_CURRENT_LIST_DIR}/../Policy")
    target_include_directories(${CMAKE_PROJECT_NAME} PRIVATE "${policy}")
    target_sources(${CMAKE_PROJECT_NAME} PRIVATE "${policy}/power_policy.c"
        "${policy}/pd_monitor.c"
        "${policy}/cooling.c" "${policy}/update.c" "${policy}/wav.c" "${policy}/control.c"
        "${policy}/live_spi.c" "${policy}/phy.c" "${policy}/wired.c" "${policy}/usb_audio.c")
    # Fail linking if regeneration restores a live option-byte programming call.
    target_link_options(${CMAKE_PROJECT_NAME} PRIVATE "-Wl,--wrap=HAL_FLASHEx_OBProgram")
endif()
