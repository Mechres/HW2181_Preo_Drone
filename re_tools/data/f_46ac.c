/* r2dec pseudo code output (r2 6.2.0) */
/* re_tools/../fw_full.bin @ 0x46ac */
#include <stdint.h>
 
void fcn_000046ac (int32_t arg_2ch, int32_t arg_30h) {
    int16_t var_20h;
    int32_t var_24h;
    r0 = sp + 0x20;
    r0 = *((r0 + 0xa));
    r7 = *((sp + 0x30));
    r4 = *((sp + 0x2c));
    if (r0 != 0) {
        r0 = r7;
        fcn_00005c94 ();
        r2 = 0;
        r3 = *(0x4704);
        r0 = fcn_000054a2 ();
        r5 = r0;
        r6 = r1;
        r0 = *((sp + 0x24));
        fcn_00005c94 ();
        r2 = r5;
        r3 = r6;
        r0 = fcn_000059e0 ();
        r5 = r0;
        r6 = r1;
        r1 = r7;
        r0 = *((r4 + 0x44));
        fcn_00006fb0 ();
        fcn_00005c94 ();
        r2 = r5;
        r3 = r6;
        fcn_00005476 ();
        fcn_00005108 ();
        *((r4 + 0x44)) = r0;
        *((r4 + 0x5c)) = r0;
    }
    return uint32_t (*r3)() ();
}
