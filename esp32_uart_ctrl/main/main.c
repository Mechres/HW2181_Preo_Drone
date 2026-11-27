/* HW2181 EUART0 controller: sends the 8-byte packet the drone's camera
 * module would send. See ../SESSION4_GATE_FINDINGS.md and ../STAGE2_FLIGHT_LOOP_RE.md.
 *
 *   [0x66][pitch][roll][throttle][yaw][buttons][xor(b1..b5)][0x99], 19200 8N1
 *
 * Byte order (verified by emulator math trace): byte1 = pitch, byte2 = roll, byte3 =
 * throttle (altitude-setpoint rate stick, 0x80 neutral; held at 0 for ~1.6 s = disarm),
 * byte4 = yaw (rate). Centre 0x80 for all. Earlier versions sent byte1 as "throttle"
 * = 0 (full pitch) and later [pitch][yaw][throttle][roll]; both were wrong.
 *
 * Wiring: ESP32 TX_PIN -> drone pin 28 (PB4, via ~1k) or camera connector
 * signal pin; common GND; camera module disconnected. PROPS OFF.
 *
 * USB serial commands (line based, e.g. "t 120\n"):
 *   t N  throttle (byte3)   y N yaw (byte4)   p N pitch (byte1)   r N roll (byte2)   b N buttons   (0..255)
 *   m N  set throttle cap (default 255)   c  centre all sticks (0x80) and CLEAR the stop latch
 *   x    EMERGENCY STOP: sticks centre, buttons bit 0x04 pulsed 300 ms (verified: state 2 -> 0
 *        within 0.3 s). LATCHES: axes and takeoff are refused until 'c'.
 *   l    LAND: buttons bit 0x02 pulsed 300 ms (verified: state 2 -> 4, then 0
 *        after ~6 s)   k  takeoff: buttons bit 0x01 pulsed 1.5 s (state 0 -> 3)
 *   z / g  pause / resume packet transmission (test the drone's signal-loss timeout)
 *   v    show latest drone telemetry (needs the PA9 status patch)   w  toggle live telemetry printing
 *   s    status
 * Any bare Enter or space also does 'x'.
 */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/uart.h"
#include "driver/gpio.h"
#include "driver/usb_serial_jtag.h"
#include "esp_log.h"
#include "nvs_flash.h"
#include "ctrl.h"
void wifi_ctrl_start(void);
void wifi_ctrl_status(char *out, int n);
void wifi_ctrl_join(void);
void wifi_ctrl_scan(void);

#define TX_PIN      4                 /* -> drone pin 28 (PB4, EUART0 RX) via ~1k */
#define RX_PIN      5                 /* <- drone pin 48 (PA9 = UART1 TX, status packets; LED pin) */
#define DRONE_UART  UART_NUM_1
#define BAUD        19200
#define PERIOD_MS   20

static volatile uint8_t thr = 0x80, yaw = 0x80, pit = 0x80, rol = 0x80, btn = 0;
static volatile uint8_t thr_cap = 255;
static volatile int estop = 0;           /* latch: axes + takeoff refused until ctrl_resume() */
static volatile int paused = 0;        /* test: stop sending packets */
static volatile int pulse_ticks = 0;   /* remaining 20 ms ticks of a button pulse */
static volatile uint8_t pulse_btn = 0;

#define PULSE(bit, ms) do { pulse_btn = (bit); pulse_ticks = (ms) / PERIOD_MS; } while (0)

/* ---- drone status packets: A5 | state | batL | batH | link | flags | xor | 5A  (see patches/STATUS_TX_PATCH.md) ---- */
static volatile uint8_t tlm_state = 0, tlm_link = 0, tlm_flags = 0;
static volatile uint16_t tlm_bat = 0;
static volatile uint32_t tlm_last_ms = 0, tlm_count = 0, tlm_bad = 0;
static volatile int tlm_watch = 0;
static volatile uint32_t rx_raw = 0; static volatile uint8_t rx_last[8];
static volatile int rx_inv = 0;
static uint8_t cap[96]; static volatile int cap_n = -1;   /* 'd': capture next 96 raw bytes */
static float tlm_volts(uint16_t bat) { return (4046.9f - (float)bat) / 556.2f; }

static void say(const char *s) { usb_serial_jtag_write_bytes(s, strlen(s), pdMS_TO_TICKS(50)); }
void ctrl_say(const char *s) { say(s); }
static uint32_t now_ms(void) { return xTaskGetTickCount() * portTICK_PERIOD_MS; }

/* ---- Wi-Fi link watchdog: if the Wi-Fi client goes silent (or disconnects) while the drone is (or may be) flying,
 * command a controlled landing at once (the drone's own signal-loss reaction after 3.2 s is a fast thrust collapse). ---- */
#define WIFI_TIMEOUT_MS 400
static volatile uint32_t wifi_last_ms = 0; static volatile int wifi_seen_once = 0, wifi_fs_fired = 0;
static void wifi_failsafe_check(void)
{
    if (!wifi_seen_once || wifi_fs_fired) return;
    if (now_ms() - wifi_last_ms <= WIFI_TIMEOUT_MS) return;
    wifi_fs_fired = 1;
    pit = rol = yaw = 0x80; thr = 0x80;
    /* Latch only when we actually command a landing: a client that vanishes while the drone is
     * on the ground must not be able to re-apply a stale full-throttle stick on reconnect. */
    if (tlm_count == 0 || tlm_state == 2 || tlm_state == 3) {
        estop = 1; PULSE(0x02, 300); say("WIFI LOST -> landing, LATCHED (press c / RESUME)\r\n");
    }
    else say("WIFI LOST (drone not flying)\r\n");
}
void ctrl_wifi_seen(void) { wifi_last_ms = now_ms(); wifi_seen_once = 1; wifi_fs_fired = 0; }
void ctrl_wifi_gone(void) { wifi_last_ms = 0; }        /* forces the timeout on the next tick */
void ctrl_set_axes(uint8_t p, uint8_t r, uint8_t t, uint8_t y) { if (estop) return; if (t > thr_cap) t = thr_cap; pit = p; rol = r; thr = t; yaw = y; }
void ctrl_takeoff(void) { if (estop) return; PULSE(0x01, 1500); }
void ctrl_land(void) { PULSE(0x02, 300); }             /* always allowed, even while latched */
void ctrl_estop(void) { estop = 1; thr = 0x80; btn = 0; yaw = pit = rol = 0x80; PULSE(0x04, 300); }
void ctrl_resume(void) { estop = 0; thr = yaw = pit = rol = 0x80; }
void ctrl_get_tlm(ctrl_tlm_t *t)
{
    t->state = tlm_state; t->link = tlm_link; t->flags = tlm_flags; t->bat = tlm_bat; t->count = tlm_count; t->volts = tlm_volts(tlm_bat);
    t->latched = estop;
    t->age_ms = tlm_count ? now_ms() - tlm_last_ms : 0xffffffff;
    t->raw = rx_raw; t->bad = tlm_bad; t->inv = rx_inv;
}

static void tx_task(void *arg)
{
    TickType_t last = xTaskGetTickCount();
    for (;;) {
        wifi_failsafe_check();
        uint8_t bb = btn;
        if (pulse_ticks > 0) { bb = pulse_btn; pulse_ticks--; }
        uint8_t b[8] = {0x66, pit, rol, thr, yaw, bb, 0, 0x99};
        b[6] = b[1] ^ b[2] ^ b[3] ^ b[4] ^ b[5];
        if (!paused) uart_write_bytes(DRONE_UART, b, sizeof b);
        vTaskDelayUntil(&last, pdMS_TO_TICKS(PERIOD_MS));
    }
}

static void rx_task(void *arg)
{
    uint8_t f[8]; int n = 0; uint8_t prev_state = 0xff, prev_flags = 0xff;
    uint32_t last_inv_ms = xTaskGetTickCount() * portTICK_PERIOD_MS;
    for (;;) {
        uint8_t ch;
        if (uart_read_bytes(DRONE_UART, &ch, 1, pdMS_TO_TICKS(100)) != 1) {
            uint32_t now = xTaskGetTickCount() * portTICK_PERIOD_MS;
            if ((tlm_count == 0 || now - tlm_last_ms > 2000) && now - last_inv_ms > 2000) {
                rx_inv = !rx_inv;
                uart_set_line_inverse(DRONE_UART, rx_inv ? UART_SIGNAL_RXD_INV : 0);
                last_inv_ms = now;
            }
            continue;
        }
        rx_last[rx_raw & 7] = ch; rx_raw++;
        if (cap_n >= 0 && cap_n < (int)sizeof cap) cap[cap_n++] = ch;
        if (n == 0 && ch != 0xA5) {
            uint32_t now = xTaskGetTickCount() * portTICK_PERIOD_MS;
            if ((tlm_count == 0 || now - tlm_last_ms > 2000) && now - last_inv_ms > 2000) {
                rx_inv = !rx_inv;
                uart_set_line_inverse(DRONE_UART, rx_inv ? UART_SIGNAL_RXD_INV : 0);
                last_inv_ms = now;
            }
            continue;
        }
        f[n++] = ch;
        if (n < 8) continue;
        n = 0;
        uint8_t x = f[1] ^ f[2] ^ f[3] ^ f[4] ^ f[5];
        if (f[7] != 0x5A || f[6] != x) { tlm_bad++; continue; }
        tlm_state = f[1]; tlm_bat = f[2] | (f[3] << 8); tlm_link = f[4]; tlm_flags = f[5];
        tlm_last_ms = xTaskGetTickCount() * portTICK_PERIOD_MS; tlm_count++;
        last_inv_ms = tlm_last_ms;
        if (tlm_watch || tlm_state != prev_state || tlm_flags != prev_flags) {
            char m[96];
            snprintf(m, sizeof m, "TLM state=%u bat=%u (%.2f V) link=%u flags=%u%s%s%s (inv=%d)\r\n", tlm_state, tlm_bat, tlm_volts(tlm_bat),
                     tlm_link, tlm_flags, (tlm_flags & 1) ? " LOWBAT" : "", (tlm_flags & 2) ? " LAND-LATCH" : "", (tlm_flags & 4) ? " CAL" : "", rx_inv);
            say(m); prev_state = tlm_state; prev_flags = tlm_flags;
        }
    }
}

static void stop_all(void) { estop = 1; thr = 0x80; btn = 0; yaw = pit = rol = 0x80; PULSE(0x04, 300); }

static void handle(char *l)
{
    while (*l == ' ') l++;
    char c = *l; long v = strtol(l + 1, NULL, 0);
    if (v < 0) v = 0;
    if (v > 255) v = 255;
    char m[96];
    switch (c) {
    case 0: case 'x': stop_all(); say("STOP (latched - press c to resume)\r\n"); return;
    case 't': if (estop) { say("LATCHED - press c first\r\n"); return; } if (v > thr_cap) { v = thr_cap; say("capped\r\n"); } thr = v; break;
    case 'y': if (estop) { say("LATCHED - press c first\r\n"); return; } yaw = v; break;
    case 'p': if (estop) { say("LATCHED - press c first\r\n"); return; } pit = v; break;
    case 'r': if (estop) { say("LATCHED - press c first\r\n"); return; } rol = v; break;
    case 'b': btn = v; break;
    case 'm': thr_cap = v; break;
    case 'l': PULSE(0x02, 300); say("LAND\r\n"); return;
    case 'k': if (estop) { say("LATCHED - press c first\r\n"); return; } PULSE(0x01, 1500); say("TAKEOFF\r\n"); return;
    case 'z': paused = 1; say("TX PAUSED (signal-loss test)\r\n"); return;
    case 'g': paused = 0; say("TX RESUMED\r\n"); return;
    case 'c': ctrl_resume(); break;
    case 's': break;
    case 'i': rx_inv = !rx_inv; uart_set_line_inverse(DRONE_UART, rx_inv ? UART_SIGNAL_RXD_INV : 0);
        say(rx_inv ? "RX inverted\r\n" : "RX normal\r\n"); return;
    case 'v': { char t[140]; uint32_t age = xTaskGetTickCount() * portTICK_PERIOD_MS - tlm_last_ms;
        snprintf(t, sizeof t, "raw=%u tlm ok=%u bad=%u age=%ums state=%u bat=%u (%.2f V) link=%u flags=%u inv=%d\r\n", (unsigned)rx_raw, (unsigned)tlm_count, (unsigned)tlm_bad, (unsigned)(tlm_count ? age : 0), tlm_state, tlm_bat, tlm_volts(tlm_bat), tlm_link, tlm_flags, rx_inv);
        say(t); return; }
    case 'd': { cap_n = 0; vTaskDelay(pdMS_TO_TICKS(1500)); int n = cap_n; cap_n = -1; char t[400]; int o = snprintf(t, sizeof t, "RAW %d bytes:", n);
        for (int i = 0; i < n && o < (int)sizeof t - 6; i++) o += snprintf(t + o, sizeof t - o, " %02x", cap[i]);
        say(t); say("\r\n"); return; }
    case 'n': { char t[160]; wifi_ctrl_status(t, sizeof t); say(t); return; }
    case 'a': wifi_ctrl_scan(); return;
    case 'j': wifi_ctrl_join(); say("home wifi: connect attempt started\r\n"); return;
    case 'q': { char t[64]; snprintf(t, sizeof t, "GPIO%d level=%d\r\n", RX_PIN, gpio_get_level(RX_PIN)); say(t); return; }
    case 'w': tlm_watch = !tlm_watch; say(tlm_watch ? "TLM watch on\r\n" : "TLM watch off\r\n"); return;
    default: say("? t y p r b m c x l k z g v w n j q d s\r\n"); return;
    }
    snprintf(m, sizeof m, "thr=%u yaw=%u pit=%u rol=%u btn=%u cap=%u%s\r\n", thr, yaw, pit, rol, btn, thr_cap, estop ? " LATCHED" : "");
    say(m);
}

void app_main(void)
{
    uart_config_t cfg = { .baud_rate = BAUD, .data_bits = UART_DATA_8_BITS, .parity = UART_PARITY_DISABLE,
                          .stop_bits = UART_STOP_BITS_1, .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
                          .source_clk = UART_SCLK_DEFAULT };
    ESP_ERROR_CHECK(uart_driver_install(DRONE_UART, 256, 0, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(DRONE_UART, &cfg));
    ESP_ERROR_CHECK(uart_set_pin(DRONE_UART, TX_PIN, RX_PIN, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
    gpio_pullup_en(RX_PIN);

    esp_err_t nv = nvs_flash_init(); if (nv == ESP_ERR_NVS_NO_FREE_PAGES || nv == ESP_ERR_NVS_NEW_VERSION_FOUND) { nvs_flash_erase(); nvs_flash_init(); }
    usb_serial_jtag_driver_config_t uc = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&uc));

    xTaskCreate(tx_task, "tx", 2048, NULL, 5, NULL);
    xTaskCreate(rx_task, "rx", 3072, NULL, 4, NULL);
    wifi_ctrl_start();
    say("hw2181 uart ctrl ready (props off!). x = stop (latched), c = resume\r\n");

    char line[32]; int n = 0;
    for (;;) {
        uint8_t ch;
        if (usb_serial_jtag_read_bytes(&ch, 1, pdMS_TO_TICKS(100)) != 1) continue;
        if (ch == '\r' || ch == '\n') { line[n] = 0; handle(line); n = 0; }
        else if (ch == ' ' && n == 0) { stop_all(); say("STOP (latched - press c to resume)\r\n"); }
        else if (n < (int)sizeof line - 1) line[n++] = ch;
    }
}
