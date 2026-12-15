/* Includes the real firmware source and calls its watermark() on test frames; writes each frame as
 * 'A' + 320 bytes to stdout, exactly as the firmware sends it. Built and run by test_pico_watermark.py. */
#define main pico_main
#include "../firmware/pico-mic/main.c"
#undef main
int stdio_usb;
void stdio_init_all(void) {} void stdio_set_translate_crlf(void *p, bool b) { (void)p; (void)b; }
void gpio_init(int p) { (void)p; } void gpio_set_dir(int p, bool b) { (void)p; (void)b; }
void gpio_pull_up(int p) { (void)p; } int gpio_get(int p) { (void)p; return 1; }
bool stdio_usb_connected(void) { return true; } void putchar_raw(int c) { putchar(c); }
void adc_init(void) {} void adc_gpio_init(int p) { (void)p; } void adc_select_input(int p) { (void)p; }
void adc_fifo_setup(bool a, bool b, int c, bool d, bool e) { (void)a; (void)b; (void)c; (void)d; (void)e; }
void adc_set_clkdiv(float f) { (void)f; } void adc_run(bool b) { (void)b; }
uint16_t adc_fifo_get_blocking(void) { return 2048; }
int main(void) {
    static const uint32_t seqs[] = { 0, 1, 255, 256, 65535, 65536, 0x12345678u, 0xffffffffu };
    for (unsigned k = 0; k < sizeof seqs / sizeof seqs[0]; k++)
        for (int flags = 0; flags < 4; flags++) {
            for (int i = 0; i < FS; i++) frame[i] = (int16_t)((i * 2654435761u + k * 97 + flags) >> 7);  /* "audio" */
            watermark(seqs[k], flags & 1, flags & 2);
            putchar('A');
            fwrite(frame, 1, sizeof frame, stdout);
        }
    return 0;
}
