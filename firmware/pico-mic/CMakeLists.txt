# Hold My Paw plan-B microphone module: Raspberry Pi Pico + analog electret mic (MAX9814) -> USB CDC-ACM.
# Build: export PICO_SDK_PATH=/path/to/pico-sdk; cmake -B build && cmake --build build  -> build/holdwell_mic.uf2
cmake_minimum_required(VERSION 3.13)
include($ENV{PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(holdwell_mic C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()
add_executable(holdwell_mic main.c)
target_link_libraries(holdwell_mic pico_stdlib hardware_adc)
pico_enable_stdio_usb(holdwell_mic 1)
pico_enable_stdio_uart(holdwell_mic 0)
pico_add_extra_outputs(holdwell_mic)
