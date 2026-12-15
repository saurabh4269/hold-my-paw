/*
 * Hold My Paw microphone module (plan B for the Raspberry Pi 5, where QNX 8 USB Audio Class capture is
 * unverified). A Raspberry Pi Pico samples an analog electret mic (MAX9814 on GP26/ADC0) at 8 kHz and
 * streams 20 ms frames over USB CDC-ACM, which QNX's devc-serusb exposes as /dev/serusbN. The frame
 * format is the same one the QEMU rig uses, so the gate and board driver do not change:
 *
 *     'A' + 160 x int16 little-endian samples
 *
 * Independent witness: the paw switch is ALSO wired to GP15 (same switch, parallel, to GND). The Pico
 * never decides anything; it only stamps what it saw into the least significant bits of the first 64
 * samples of every frame (inaudible):
 *     bits  0..15  magic 0xB0A7
 *     bits 16..47  frame sequence number
 *     bit  48      paw held at frame start      bit 49  paw held at frame end
 *     bits 50..55  reserved (0)
 *     bits 56..63  checksum: XOR of the 7 bytes above
 * The independent sink decodes this, so on real hardware it can still prove that no frame captured
 * entirely while the paw was released ever reached the cloud.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdio.h>
#include <string.h>
#include "pico/stdlib.h"
#include "hardware/adc.h"

#define RATE        8000
#define FS          160
#define PAW_WITNESS 15      /* GP15, to the paw switch (active low, internal pull-up) */
#define MIC_ADC_PIN 26      /* GP26 = ADC0 */

static int16_t frame[FS];

static void watermark(uint32_t seq, int held_start, int held_end) {
    uint8_t b[8];
    b[0] = 0xA7; b[1] = 0xB0;
    b[2] = seq; b[3] = seq >> 8; b[4] = seq >> 16; b[5] = seq >> 24;
    b[6] = (uint8_t)((held_start ? 1 : 0) | (held_end ? 2 : 0));
    b[7] = b[0] ^ b[1] ^ b[2] ^ b[3] ^ b[4] ^ b[5] ^ b[6];
    for (int i = 0; i < 64; i++) {
        int bit = (b[i >> 3] >> (i & 7)) & 1;
        frame[i] = (int16_t)((frame[i] & ~1) | bit);
    }
}

int main(void) {
    stdio_init_all();
    stdio_set_translate_crlf(&stdio_usb, false);
    gpio_init(PAW_WITNESS);
    gpio_set_dir(PAW_WITNESS, GPIO_IN);
    gpio_pull_up(PAW_WITNESS);
    adc_init();
    adc_gpio_init(MIC_ADC_PIN);
    adc_select_input(0);
    adc_fifo_setup(true, false, 1, false, false);
    adc_set_clkdiv(48000000.0f / RATE - 1.0f);   /* ADC clock 48 MHz -> 8 kHz conversions */
    adc_run(true);

    int32_t dc = 2048 << 8;                        /* running DC estimate (Q8) */
    uint32_t seq = 0;
    for (;;) {
        int held_start = !gpio_get(PAW_WITNESS);
        for (int i = 0; i < FS; i++) {
            int v = adc_fifo_get_blocking();
            dc += ((v << 8) - dc) >> 10;
            int s = (v - (dc >> 8)) * 16;
            frame[i] = (int16_t)(s > 32767 ? 32767 : s < -32768 ? -32768 : s);
        }
        int held_end = !gpio_get(PAW_WITNESS);
        watermark(seq++, held_start, held_end);
        if (stdio_usb_connected()) {
            putchar_raw('A');
            fwrite(frame, 1, sizeof frame, stdout);
            fflush(stdout);
        }
    }
}
