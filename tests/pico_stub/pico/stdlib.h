/* Host stub of the Pico SDK, just enough to compile firmware/pico-mic/main.c on a PC so its
 * watermark() can be tested against the sink's decoder (tests/test_pico_watermark.py). */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#define GPIO_IN false
extern int stdio_usb;
void stdio_init_all(void); void stdio_set_translate_crlf(void *, bool);
void gpio_init(int); void gpio_set_dir(int, bool); void gpio_pull_up(int); int gpio_get(int);
bool stdio_usb_connected(void); void putchar_raw(int);
