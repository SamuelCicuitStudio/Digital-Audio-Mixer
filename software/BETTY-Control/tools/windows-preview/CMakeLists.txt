# SPDX-License-Identifier: MIT
cmake_minimum_required(VERSION 3.20)
project(BettyControl LANGUAGES CXX)
enable_testing()
add_executable(betty_control_test tests/test_session.cpp)
target_compile_features(betty_control_test PRIVATE cxx_std_17)
target_include_directories(betty_control_test PRIVATE src)
if(MSVC)
    target_compile_options(betty_control_test PRIVATE /W4 /WX /permissive-)
else()
    target_compile_options(betty_control_test PRIVATE -Wall -Wextra -Werror -Wpedantic)
endif()
add_test(NAME control_session COMMAND betty_control_test)

if(WIN32)
    set(BETTY_WEBVIEW "${CMAKE_CURRENT_SOURCE_DIR}/../../../../third_party/windows_development/local/webview2"
        CACHE PATH "Extracted WebView2 SDK for x64")
    set(BETTY_CONSOLE "${CMAKE_CURRENT_SOURCE_DIR}/../../../../control-ui"
        CACHE PATH "Source of the shared BETTY console")
    if(NOT EXISTS "${BETTY_WEBVIEW}/WebView2.h")
        message(FATAL_ERROR "Fetch the SDK with third_party/windows_development/webview2.ps1")
    endif()
    add_executable(betty_control WIN32 src/desktop.cpp)
    set_target_properties(betty_control PROPERTIES OUTPUT_NAME "BETTY Control")
    target_compile_features(betty_control PRIVATE cxx_std_17)
    target_compile_definitions(betty_control PRIVATE UNICODE _UNICODE)
    target_include_directories(betty_control SYSTEM PRIVATE "${BETTY_WEBVIEW}")
    target_link_libraries(betty_control PRIVATE "${BETTY_WEBVIEW}/WebView2Loader.dll.lib" ole32 shell32)
    if(MSVC)
        target_compile_options(betty_control PRIVATE /utf-8 /W4 /WX /permissive-)
    endif()
    set(dest "$<TARGET_FILE_DIR:betty_control>")
    add_custom_target(control_assets ALL
        COMMAND ${CMAKE_COMMAND} -E copy_if_different "${BETTY_WEBVIEW}/WebView2Loader.dll" "${dest}"
        COMMAND ${CMAKE_COMMAND} -E copy_if_different "${BETTY_WEBVIEW}/LICENSE.txt" "${dest}/WebView2-LICENSE.txt"
        COMMAND ${CMAKE_COMMAND} -E make_directory "${dest}/console"
        COMMAND ${CMAKE_COMMAND} -E copy_if_different "${BETTY_CONSOLE}/index.html" "${dest}/console"
        VERBATIM)
    foreach(folder css js assets/brand assets/fonts assets/icons)
        add_custom_command(TARGET control_assets POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_directory "${BETTY_CONSOLE}/${folder}" "${dest}/console/${folder}"
            VERBATIM)
    endforeach()
    add_test(NAME desktop_preview COMMAND betty_control --smoke)
    set_tests_properties(desktop_preview PROPERTIES TIMEOUT 50)
endif()
