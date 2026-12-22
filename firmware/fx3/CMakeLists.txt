cmake_minimum_required(VERSION 3.20)
project(betty_fx3 C)
add_library(fx3_stream worker.c supervisor.c attach.c stream.c uac2.c period.c descriptors.c bridge.c link.c)
target_compile_features(fx3_stream PUBLIC c_std_11)
if(CMAKE_CROSSCOMPILING)
  set(FX3_SDK "$ENV{FX3_INSTALL_PATH}" CACHE PATH "Infineon FX3 SDK 1.3.5 root")
  if(NOT FX3_SDK)
    message(STATUS "Packet library only. Set FX3_SDK for the engineering image.")
    return()
  endif()
  enable_language(ASM)
  find_package(Python3 REQUIRED COMPONENTS Interpreter)
  set(fw "${FX3_SDK}/fw_build/fx3_fw")
  set(api "${FX3_SDK}/fw_lib/1_3_5")
  find_program(ELF2IMG elf2img PATHS "${FX3_SDK}/util/elf2img" NO_DEFAULT_PATH REQUIRED)
  set(gpif "${CMAKE_CURRENT_BINARY_DIR}/gpif")
  add_custom_command(OUTPUT "${gpif}/betty_gpif.h"
      BYPRODUCTS "${gpif}/betty_gpif.mem"
      COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/firmware/fx3/gpif.py"
              "${FX3_SDK}" "${gpif}"
      DEPENDS ../../scripts/firmware/fx3/gpif.py ../../fpga/contracts/fx3.csv
              "${FX3_SDK}/GPIFII Designer/bin/cyconsoletool.exe" VERBATIM)
  add_executable(betty_fx3_check device.c endpoints.c worker_sdk.c supervisor_bus.c gpif.c "${gpif}/betty_gpif.h"
                 "${fw}/cyfx_gcc_startup.S" "${fw}/cyfxtx.c")
  target_include_directories(betty_fx3_check PRIVATE "${gpif}")
  set_target_properties(betty_fx3_check PROPERTIES SUFFIX ".elf" C_STANDARD 11)
  target_compile_options(fx3_stream PRIVATE -fshort-wchar)
  target_compile_options(betty_fx3_check PRIVATE -mcpu=arm926ej-s -marm -fshort-wchar)
  target_compile_definitions(betty_fx3_check PRIVATE CYU3P_FX3=1 __CYU3P_TX__=1 TX_ENABLE_EVENT_TRACE)
  target_include_directories(betty_fx3_check SYSTEM PRIVATE "${api}/inc")
  target_link_options(betty_fx3_check PRIVATE -Wl,-u,fx_attach,-u,fx_service,-u,fx_bus_start,-u,fx_bus_exchange -nostartfiles -Wl,-e,CyU3PFirmwareEntry
                      "-T${fw}/fx3.ld" -Wl,-Map=betty_fx3_check.map)
  target_link_libraries(betty_fx3_check PRIVATE fx3_stream -Wl,--start-group
      "${api}/fx3_release/libcyu3sport.a" "${api}/fx3_release/libcyu3lpp.a"
      "${api}/fx3_release/libcyfxapi.a" "${api}/fx3_release/libcyu3threadx.a"
      c gcc -Wl,--end-group)
  add_custom_command(OUTPUT betty_fx3_check.img
      COMMAND "${ELF2IMG}" -i $<TARGET_FILE:betty_fx3_check> -o betty_fx3_check.img
      COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/firmware/fx3/check_image.py" betty_fx3_check.img
      DEPENDS betty_fx3_check ../../scripts/firmware/fx3/check_image.py VERBATIM)
  add_custom_target(image ALL DEPENDS betty_fx3_check.img)
  return()
endif()
include(CTest)
if(BUILD_TESTING)
  find_package(Python3 REQUIRED COMPONENTS Interpreter)
  add_test(NAME fx3_spi_boot COMMAND "${Python3_EXECUTABLE}" -B "${CMAKE_CURRENT_SOURCE_DIR}/../../scripts/firmware/fx3/test_image.py")
  add_executable(fx3_attach_test test_attach.c)
  target_link_libraries(fx3_attach_test PRIVATE fx3_stream)
  add_test(NAME fx3_attach COMMAND fx3_attach_test)
  add_executable(fx3_bridge_test test_bridge.c)
  target_link_libraries(fx3_bridge_test PRIVATE fx3_stream)
  add_test(NAME fx3_bridge COMMAND fx3_bridge_test)
  add_executable(fx3_descriptor_test test_descriptors.c)
  target_link_libraries(fx3_descriptor_test PRIVATE fx3_stream)
  add_test(NAME fx3_descriptors COMMAND fx3_descriptor_test)
  add_executable(fx3_test test_stream.c)
  target_link_libraries(fx3_test PRIVATE fx3_stream)
  add_test(NAME fx3_stream COMMAND fx3_test)
  add_executable(fx3_uac_test test_uac2.c)
  target_link_libraries(fx3_uac_test PRIVATE fx3_stream)
  add_test(NAME fx3_uac2 COMMAND fx3_uac_test)
  add_executable(fx3_period_test test_period.c)
  target_link_libraries(fx3_period_test PRIVATE fx3_stream)
  add_test(NAME fx3_period COMMAND fx3_period_test)
  # The fixtures use assert for both operations and checks, including Release.
  foreach(test_target fx3_attach_test fx3_bridge_test fx3_descriptor_test fx3_test fx3_uac_test fx3_period_test)
    if(MSVC)
      target_compile_options(${test_target} PRIVATE /UNDEBUG)
    else()
      target_compile_options(${test_target} PRIVATE -UNDEBUG)
    endif()
  endforeach()
endif()
