# SPDX-License-Identifier: MIT
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm926ej-s)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
find_program(CMAKE_C_COMPILER NAMES arm-none-eabi-gcc REQUIRED)
set(CMAKE_C_FLAGS_INIT "-mcpu=arm926ej-s -marm -mfloat-abi=soft -ffunction-sections -fdata-sections -Wall -Wextra")
