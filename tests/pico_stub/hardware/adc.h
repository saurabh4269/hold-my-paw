/* Host stub, see ../pico/stdlib.h */
#include <stdint.h>
#include <stdbool.h>
void adc_init(void); void adc_gpio_init(int); void adc_select_input(int);
void adc_fifo_setup(bool, bool, int, bool, bool); void adc_set_clkdiv(float); void adc_run(bool);
uint16_t adc_fifo_get_blocking(void);
