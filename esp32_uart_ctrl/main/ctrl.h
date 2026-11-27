/* Control API implemented in main.c, used by wifi_ctrl.c (and anything else that wants to fly the drone). */
#pragma once
#include <stdint.h>
typedef struct { uint8_t state, link, flags; uint16_t bat; uint32_t age_ms, count; float volts; int latched; uint32_t raw, bad; int inv; } ctrl_tlm_t;
void ctrl_set_axes(uint8_t pit, uint8_t rol, uint8_t thr, uint8_t yaw);   /* 0..255, 0x80 = centre; throttle is a climb/descend rate stick. REFUSED while latched */
void ctrl_takeoff(void);      /* buttons bit 0x01 for 1.5 s: state 0 -> 3 -> 2 (climbs to +1.2 m). REFUSED while latched */
void ctrl_land(void);         /* buttons bit 0x02: controlled landing (0.5 m/s ramp). Always allowed */
void ctrl_estop(void);        /* buttons bit 0x04 + latch: axes and takeoff refused until ctrl_resume() */
void ctrl_resume(void);       /* clear the stop/failsafe latch; sticks are forced to centre */
void ctrl_wifi_seen(void);    /* call on every valid Wi-Fi control message (feeds the link watchdog) */
void ctrl_wifi_gone(void);    /* call when the Wi-Fi client disconnects (triggers the landing failsafe now) */
void ctrl_get_tlm(ctrl_tlm_t *t);
void ctrl_say(const char *s); /* USB console print */
