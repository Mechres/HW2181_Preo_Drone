/* r2dec pseudo code output (r2 6.2.0) */
/* re_tools/../fw_full.bin @ 0x40aa */
#include <stdint.h>
 
void fcn_000040aa (int32_t arg_16ch, int32_t arg_174h, int32_t arg_178h, int16_t arg_180h, int32_t arg_184h, int32_t arg_188h, int32_t arg_18ch, int32_t arg_198h, int32_t arg_19ch, int16_t arg_1a0h, int32_t arg_1a4h, int32_t arg_1a8h, int32_t arg_1b8h, int32_t arg_1c0h, int32_t arg_1c4h, int32_t arg_1c8h, int32_t arg_1cch, int32_t arg_1d0h, int32_t arg_1d4h, int32_t arg_1d8h, int32_t arg_1dch, int32_t arg_1e4h) {
    int32_t var_0h;
    int32_t var_4h;
    int32_t var_8h;
    int32_t var_ch;
    int32_t var_10h;
    int32_t var_14h;
    int32_t var_18h;
    int32_t var_1ch;
    int16_t var_38h;
    r2 = sp + 0x1a0;
    r0 = *((sp + 0x1a8));
    r1 = *((r2 + 0x1e));
    r4 = *((sp + 0x16c));
    *((sp + 0x10)) = r1;
    if (r0 != 0) {
        r0 = *((sp + 0x1cc));
        void (*0x5c94)(uint32_t) (r0);
        r2 = 0;
        r3 = *(0x44c2);
        r0 = void (*0x54a2)(uint32_t, uint32_t) (r2, r3);
        r6 = r0;
        r7 = r1;
        r0 = *((sp + 0x1c0));
        void (*0x5c94)(uint32_t) (r0);
        r2 = r6;
        r3 = r7;
        r0 = void (*0x59e0)(uint32_t, uint32_t) (r2, r3);
        r6 = r0;
        r7 = r1;
        r0 = *((r4 + 0x50));
        r1 = *((sp + 0x1cc));
        r0 = void (*0x6fb0)(uint32_t, uint32_t) (r0, r1);
        void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
        r2 = r6;
        r3 = r7;
        r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
        void (*0x5108)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
        *((r4 + 0x50)) = r0;
        r1 = *((sp + 0x1d4));
        void (*0x3070)(uint32_t, uint32_t) (r0, r1);
        r1 = *((sp + 0x1a0));
        r0 = void (*0x6fb0)(uint32_t) (r1);
        void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
        r2 = *(0x44c4);
        r3 = *(0x44ca);
        r0 = void (*0x59e0)(uint32_t, uint32_t) (r2, r3);
        r6 = r0;
        r7 = r1;
        r0 = *((r4 + 0x54));
        void (*0x5c94)(uint32_t) (r0);
        r2 = r6;
        r3 = r7;
        r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
        void (*0x5108)(uint32_t) (r0);
        *((r4 + 0x54)) = r0;
        r0 = *((sp + 0x10));
        if (r0 != 1) {
            goto label_4;
        }
        r6 = *((r4 + 0x44));
        *((r4 + 0x48)) = r6;
        r0 = *((sp + 0x1c8));
        void (*0x5c94)(uint32_t) (r0);
        r2 = 0;
        r3 = *(0x44c2);
        r0 = void (*0x54a2)(uint32_t, uint32_t) (r2, r3);
        r5 = r0;
        *(sp) = r1;
        r0 = *((sp + 0x1b8));
        void (*0x5c94)(uint32_t, uint32_t) (r0, r1);
        r2 = r5;
        r3 = *(sp);
        r0 = void (*0x59e0)(uint32_t, uint32_t) (r2, r3);
        r5 = r0;
        *(sp) = r1;
        r0 = r6;
        r1 = *((sp + 0x1c8));
        r0 = void (*0x6fb0)(uint32_t, uint32_t) (r0, r1);
        void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
        r2 = r5;
        r3 = *(sp);
        r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
        r0 = void (*0x5108)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
        r7 = r0;
        *((r4 + 0x44)) = r0;
        r0 = *((sp + 0x1c4));
        void (*0x5ef0)(uint32_t) (r0);
        r1 = *((sp + 0x1a0));
        r0 = void (*0x6fb0)(uint32_t) (r1);
        r5 = r0;
        r1 = r7;
        r0 = r6;
        void (*0x70d0)(uint32_t, uint32_t) (r0, r1);
        r1 = r5;
        void (*0x5cec)(uint32_t) (r1);
        *((r4 + 0x4c)) = r0;
        r1 = *((sp + 0x1d8));
        void (*0x3070)(uint32_t, uint32_t) (r0, r1);
        *((r4 + 0x4c)) = r0;
        r0 = 1;
        r1 = *((sp + 0x1dc));
        r0 <<= 0x1f;
        r1 ^= r0;
        r0 = *((r4 + 0x54));
        r2 = *((sp + 0x1dc));
        r0 = void (*0x303e)(uint32_t, uint32_t, uint32_t) (r0, r1, r2);
        r7 = r0;
        r0 = *((sp + 0x1d0));
        void (*0x5c94)(uint32_t) (r0);
        r2 = 0;
        r3 = *(0x44c2);
    } else {
        goto label_4;
    }
    r0 = void (*0x54a2)(uint32_t) (r0);
    r5 = r0;
    r6 = r1;
    r0 = *((r4 + 0x4c));
    void (*0x5c94)(uint32_t) (r0);
    r2 = r5;
    r3 = r6;
    void (*0x59e0)(uint32_t, uint32_t) (r2, r3);
    r6 = r1;
    r5 = r0;
    r0 = r7;
    r1 = *((sp + 0x1d0));
    r0 = void (*0x6fb0)(uint32_t, uint32_t) (r0, r1);
    void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
    r2 = r5;
    r3 = r6;
    r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
    void (*0x5108)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
    *((r4 + 0x54)) = r0;
label_4:
    r3 = 0;
    r2 = *((r4 + 4));
    r1 = *((r4 + 0x10));
    r0 = *((sp + 0x174));
    r0 = void (*0x2ee2)(uint32_t, uint32_t, uint32_t, uint32_t) (r0, r1, r2, r3);
    void (*0x5ee0)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
    r5 = *(0x44cc);
    r3 = 0;
    *((r5 + 0x10)) = r0;
    r2 = *((r4 + 8));
    r1 = *((r4 + 0x14));
    r0 = *((sp + 0x178));
    r0 = void (*0x2ee2)(uint32_t, uint32_t, uint32_t, uint32_t) (r0, r1, r2, r3);
    void (*0x5ee0)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
    *((r5 + 0x14)) = r0;
    r6 = sp + 0x180;
    r0 = 0x10;
    r0 = *((r6 + r0));
    void (*0x5ee0)(uint32_t) (r0);
    *((sp + 4)) = r0;
    r1 = *((sp + 0x198));
    void (*0x6fb0)(uint32_t, uint32_t) (r0, r1);
    r1 = *((sp + 0x19c));
    void (*0x5cec)(uint32_t) (r1);
    *((sp + 0xc)) = r0;
    r0 = 0x12;
    r0 = *((r6 + r0));
    void (*0x5ee0)(uint32_t) (r0);
    *((sp + 0x14)) = r0;
    r1 = *((sp + 0x198));
    void (*0x6fb0)(uint32_t, uint32_t) (r0, r1);
    r1 = *((sp + 0x19c));
    void (*0x5cec)(uint32_t) (r1);
    *((sp + 0x1c)) = r0;
    r0 = 0x14;
    r0 = *((r6 + r0));
    void (*0x5ee0)(uint32_t) (r0);
    r1 = *((sp + 0x198));
    void (*0x6fb0)(uint32_t) (r1);
    r1 = *((sp + 0x19c));
    void (*0x5cec)(uint32_t) (r1);
    *((sp + 0x18)) = r0;
    r5 = r4;
    r2 = *((sp + 0x1e4));
    r5 += 0x60;
    r0 = *((r5 + 9));
    r1 = sp + 0x38;
    r2 <<= 2;
    r7 = r2 + r1;
    *((sp + 8)) = r0;
    if (r0 == 0) {
        goto label_5;
    }
    r0 = *((r5 + 0xa));
    r0++;
    r0 = (int16_t) r0;
    *((r5 + 0xa)) = r0;
    *(sp) = r0;
    r6 = *((r7 + 4));
    if (r0 < r6) {
        r0 = 0xe1;
        r0 <<= 2;
        *((r4 + 0x30)) = r0;
        r0 = *(0x44cc);
        r1 = 0;
        *((r0 + 8)) = r1;
        *((r0 + 0xc)) = r1;
        goto label_6;
    }
    r1 = *((sp + 0x1a0));
    r0 = *((sp + 4));
    void (*0x6fb0)(uint32_t, uint32_t) (r0, r1);
    r1 = *((sp + 0x198));
    void (*0x6fb0)(uint32_t) (r1);
    r1 = *((sp + 0x19c));
    void (*0x5cec)(uint32_t) (r1);
    r1 = *(0x44d6);
    void (*0x6ed0)(uint32_t) (r1);
    r1 = *(0x44ce);
    *((r1 + 8)) = r0;
    *((sp + 4)) = r0;
    r1 = *((sp + 0x1a0));
    r0 = *((sp + 0x14));
    void (*0x6fb0)(uint32_t, uint32_t) (r0, r1);
    r1 = *((sp + 0x198));
    void (*0x6fb0)(uint32_t) (r1);
    r1 = *((sp + 0x19c));
    void (*0x5cec)(uint32_t) (r1);
    r1 = *(0x44d8);
    void (*0x6ed0)(uint32_t) (r1);
    r1 = *(0x44cc);
    *((r1 + 0xc)) = r0;
    r1 = *((sp + 8));
    if (r1 == 3) {
        goto label_7;
    }
    if (r1 <= 3) {
        if (r1 == 1) {
            goto label_8;
        }
        if (r1 != 2) {
            goto label_6;
        }
        goto label_9;
    }
    if (r1 == 4) {
        goto label_10;
    }
    if (r1 != 0xff) {
        goto label_6;
    }
    goto label_11;
label_8:
    r1 = *(0x44cc);
    r0 = 1;
    *(r1) = r0;
    r0 = *((r7 + 0xc));
    r2 = *(sp);
    r0 = r6 + r0;
    if (r0 < r2) {
        goto label_1;
    }
    r2 = *((r7 + 0x30));
    r3 = *(0x44d2);
    r2 -= ;
    *((r1 + 2)) = r2;
    r2 = *((sp + 4));
    if (r2 >= r3) {
        r2 = *((r7 + 0x38));
        r2 -= ;
        *((r1 + 2)) = r2;
    }
    r3 = *(0x44d4);
    r2 = *((sp + 4));
    if (r2 < r3) {
        goto label_6;
    }
label_0:
    r2 = 0;
    *((r1 + 2)) = r2;
    *((r5 + 0xa)) = r0;
    goto label_6;
    do {
label_1:
        r0 = 0xff;
        goto label_12;
label_9:
        r1 = *(0x44cc);
        r0 = 2;
        *(r1) = r0;
        r0 = *((r7 + 0xc));
        r2 = *(sp);
        r0 = r6 + r0;
    } while (r0 < r2);
    r2 = *((r7 + 0x3c));
    *((r1 + 2)) = r2;
    r3 = *(0x44d8);
    r2 = *((sp + 4));
    if (r2 > r3) {
        r2 = *((r7 + 0x44));
        *((r1 + 2)) = r2;
    }
    r3 = *(0x44dc);
    r2 = *((sp + 4));
    if (r2 > r3) {
        goto label_0;
    }
    goto label_6;
label_5:
    goto label_13;
label_7:
    r3 = *(0x44cc);
    r1 = 3;
    *(r3) = r1;
    r1 = *((r7 + 0xc));
    r2 = *(sp);
    r1 = r6 + r1;
    if (r1 < r2) {
        goto label_1;
    }
    r2 = *((r7 + 0x48));
    *((r3 + 2)) = r2;
    r2 = *(0x44e0);
    if (r0 > r2) {
        r2 = *((r7 + 0x50));
        *((r3 + 2)) = r2;
    }
    r2 = *(0x44de);
    if (r0 <= r2) {
        goto label_6;
    }
label_2:
    r0 = 0;
    *((r3 + 2)) = r0;
    *((r5 + 0xa)) = r1;
    goto label_6;
label_10:
    r3 = *(0x44cc);
    r1 = 4;
    *(r3) = r1;
    r1 = *((r7 + 0xc));
    r2 = *(sp);
    r1 = r6 + r1;
    if (r1 < r2) {
        goto label_1;
    }
    r2 = *((r7 + 0x54));
    r2 -= ;
    *((r3 + 2)) = r2;
    r2 = *(0x44e6);
    if (r0 >= r2) {
        r2 = *((r7 + 0x5c));
        r2 -= ;
        *((r3 + 2)) = r2;
    }
    r2 = *(0x44d6);
    if (r0 > r2) {
        goto label_2;
    }
    goto label_6;
label_11:
    r1 = *(0x44ce);
    r0 = 0;
    *((r1 + 8)) = r0;
    *((r1 + 0xc)) = r0;
    *(r1) = r0;
    r2 = *((r7 + 0xc));
    r3 = *((r7 + 0x10));
    r2 = r6 + r2;
    r3 = r2 + r3;
    r2 = *(sp);
    if (r3 < r2) {
        r2 = *((r7 + 0x14));
        *((r1 + 6)) = r2;
        *((r5 + 0xa)) = r0;
label_12:
        *((r5 + 9)) = r0;
    } else {
label_6:
        r0 = *((sp + 8));
        if (r0 != 1) {
            if (r0 != 2) {
                goto label_14;
            }
        }
        r0 = *((r5 + 0xa));
        if (r0 > r6) {
            r1 = *(0x44cc);
            r0 = 2;
            r0 = *((r1 + r0));
            void (*0x5ee0)(uint32_t, uint32_t) (r0, r1);
            r1 = *(0x44ce);
            *((r1 + 0x14)) = r0;
            r1 = *((sp + 0x188));
            r0 = 0;
            *((r1 + 0xc)) = r0;
            r1 = *(0x44cc);
            *((r1 + 0x10)) = r0;
        }
label_14:
        r0 = *((r5 + 9));
        if (r0 != 3) {
            if (r0 != 4) {
                goto label_13;
            }
        }
        r0 = *((r5 + 0xa));
        if (r0 <= r6) {
            goto label_13;
        }
        r6 = *(0x44cc);
        r0 = 2;
        r0 = *((r6 + r0));
        void (*0x5ee0)(uint32_t) (r0);
        *((r6 + 0x10)) = r0;
        r1 = *((sp + 0x188));
        r0 = 0;
        *((r1 + 0xc)) = r0;
        *((r6 + 0x14)) = r0;
    }
label_13:
    r0 = *(0x44cc);
    r3 = 0;
    r1 = *(0x44dc);
    r2 = *((sp + 0x1c));
    r0 = *((sp + 0x180));
    r0 = void (*0x2ee2)(uint32_t, uint32_t, uint32_t, uint32_t) (r0, r1, r2, r3);
    void (*0x5ee0)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
    *((sp + 0x14)) = r0;
    r0 = *(0x44cc);
    r3 = 0;
    r1 = *(0x44e0);
    r2 = *((sp + 0xc));
    r0 = *((sp + 0x184));
    r0 = void (*0x2ee2)(uint32_t, uint32_t, uint32_t, uint32_t) (r0, r1, r2, r3);
    void (*0x5ee0)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
    *((sp + 0xc)) = r0;
    r0 = *(0x44cc);
    r1 = *((r4 + 0x2c));
    *((r0 + 0x18)) = r1;
    r3 = 0;
    r2 = *((sp + 0x18));
    r0 = *((sp + 0x188));
    r0 = void (*0x2ee2)(uint32_t, uint32_t, uint32_t, uint32_t) (r0, r1, r2, r3);
    void (*0x5ee0)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
    *((sp + 8)) = r0;
    r0 = r4;
    r0 += 0x40;
    r1 = *(r0);
    if (r1 == 1) {
        goto label_15;
    }
    r2 = *(0x44cc);
    r1 = 0;
    *((r2 + 4)) = r1;
    *((r0 + 1)) = r1;
    do {
label_3:
        r0 = *((r5 + 9));
        if (r0 != 0) {
            r1 = *(0x44ce);
            r0 = 0;
            *((r1 + 4)) = r0;
        }
        r1 = *(0x44cc);
        r0 = 6;
        r0 = *((r1 + r0));
        if (r0 > 0) {
            r0--;
            *((r1 + 6)) = r0;
        }
        r0 = *((r1 + 4));
        r1 = *((r1 + 6));
        r2 = *((r4 + 0x30));
        r0 += r1;
        r0 = r2 + r0;
        r1 = 0x37;
        __asm ("sxth r0, r0");
        r1 <<= 4;
        if (r0 > r1) {
            r0 = r1;
        }
        r0 = void (*0x5ee0)(uint32_t) (r0);
        r6 = r0;
        r1 = *((sp + 0x14));
        r0 = void (*0x6ed0)(uint32_t) (r1);
        r5 = r0;
        r1 = *((sp + 0xc));
        void (*0x6ed0)(uint32_t) (r1);
        r1 = *((sp + 8));
        r0 = void (*0x6ed0)(uint32_t) (r1);
        r0 = void (*0x5e4c)() ();
        __asm ("sxth r0, r0");
        *(sp) = r0;
        r0 = r5;
        r1 = *((sp + 0xc));
        void (*0x70d0)(uint32_t, uint32_t) (r1, r0);
        r1 = *((sp + 8));
        r0 = void (*0x70d0)(uint32_t) (r1);
        r0 = void (*0x5e4c)(uint32_t, uint32_t) (r1, r0);
        __asm ("sxth r1, r0");
        *((sp + 4)) = r1;
        r0 = r6;
        r1 = *((sp + 0x14));
        r0 = void (*0x70d0)(uint32_t, uint32_t) (r0, r1);
        r5 = r0;
        r1 = *((sp + 0xc));
        void (*0x70d0)(uint32_t) (r1);
        r1 = *((sp + 8));
        r0 = void (*0x6ed0)(uint32_t) (r1);
        r0 = void (*0x5e4c)(uint32_t, uint32_t) (r1, r0);
        __asm ("sxth r6, r0");
        r0 = r5;
        r1 = *((sp + 0xc));
        void (*0x6ed0)(uint32_t, uint32_t) (r0, r1);
        r1 = *((sp + 8));
        r0 = void (*0x70d0)(uint32_t) (r1);
        r0 = void (*0x5e4c)(uint32_t, uint32_t) (r1, r0);
        __asm ("sxth r5, r0");
        r1 = *((sp + 4));
        r0 = *(sp);
        if (r0 < r1) {
            r0 = r1;
        }
        if (r0 < r6) {
            r0 = r6;
        }
        if (r0 < r5) {
            r0 = r5;
        }
        r1 = *((r7 + 0x1c));
        __asm ("sxth r1, r1");
        if (r1 < r0) {
            r0 -= r1;
            r1 = *(sp);
            r1 -= r0;
            __asm ("sxth r1, r1");
            *(sp) = r1;
            r1 = *((sp + 4));
            r1 -= r0;
            __asm ("sxth r1, r1");
            *((sp + 4)) = r1;
            goto label_16;
label_15:
            goto label_17;
label_16:
            r1 = r6 - r0;
            r0 = r5 - r0;
            __asm ("sxth r6, r1");
            __asm ("sxth r5, r0");
        }
        r0 = *(sp);
        void (*0x59ca)(uint32_t, uint32_t) (r0, r1);
        *((sp + 0x14)) = r1;
        *((sp + 0x10)) = r0;
        r0 = *((sp + 0x1a4));
        void (*0x5c94)(uint32_t, uint32_t) (r0, r1);
        r2 = 0;
        r3 = *(0x4704);
        void (*0x54a2)(uint32_t, uint32_t) (r2, r3);
        *((sp + 0xc)) = r1;
        *((sp + 8)) = r0;
        r3 = *((sp + 0x14));
        r2 = *((sp + 0x10));
        void (*0x59e0)(uint32_t, uint32_t, uint32_t, uint32_t) (r0, r1, r2, r3);
        *((sp + 0x10)) = r0;
        *((sp + 0x14)) = r1;
        r0 = 0x32;
        r0 = *((r4 + r0));
        void (*0x5ee0)(uint32_t, uint32_t) (r0, r1);
        r1 = *((sp + 0x1a4));
        r0 = void (*0x6fb0)(uint32_t) (r1);
        void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
        r3 = *((sp + 0x14));
        r2 = *((sp + 0x10));
        r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
        void (*0x591c)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
        *((r4 + 0x32)) = r0;
        r0 = *((sp + 4));
        void (*0x59ca)(uint32_t) (r0);
        r3 = *((sp + 0xc));
        r2 = *((sp + 8));
        r0 = void (*0x59e0)(uint32_t, uint32_t) (r2, r3);
        r7 = r0;
        r0 = 0x34;
        *(sp) = r1;
        r0 = *((r4 + r0));
        void (*0x5ee0)(uint32_t, uint32_t) (r0, r1);
        r1 = *((sp + 0x1a4));
        r0 = void (*0x6fb0)(uint32_t) (r1);
        void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
        r2 = r7;
        r3 = *(sp);
        r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
        void (*0x591c)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
        *((r4 + 0x34)) = r0;
        r0 = r6;
        void (*0x59ca)(uint32_t) (r0);
        r3 = *((sp + 0xc));
        r2 = *((sp + 8));
        r0 = void (*0x59e0)(uint32_t, uint32_t) (r2, r3);
        r6 = r0;
        r0 = 0x36;
        r7 = r1;
        r0 = *((r4 + r0));
        void (*0x5ee0)(uint32_t) (r0);
        r1 = *((sp + 0x1a4));
        r0 = void (*0x6fb0)(uint32_t) (r1);
        void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
        r2 = r6;
        r3 = r7;
        r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
        void (*0x591c)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
        *((r4 + 0x36)) = r0;
        r0 = r5;
        void (*0x59ca)(uint32_t) (r0);
        r3 = *((sp + 0xc));
        r2 = *((sp + 8));
        r0 = void (*0x59e0)(uint32_t, uint32_t) (r2, r3);
        r5 = r0;
        r0 = 0x38;
        r6 = r1;
        r0 = *((r4 + r0));
        void (*0x5ee0)(uint32_t) (r0);
        r1 = *((sp + 0x1a4));
        r0 = void (*0x6fb0)(uint32_t) (r1);
        void (*0x5c94)(uint32_t, uint32_t) (r1, r0);
        r2 = r5;
        r3 = r6;
        r0 = void (*0x5476)(uint32_t, uint32_t) (r2, r3);
        void (*0x591c)(uint32_t, uint32_t, uint32_t, uint32_t) (r3, r2, r1, r0);
        *((r4 + 0x38)) = r0;
        return uint32_t (*r3)() ();
label_17:
        r0 = *((sp + 0x10));
        if (r0 != 0) {
            goto label_18;
        }
    } while (1);
label_18:
    r1 = *((r4 + 0x44));
    r0 = *((r4 + 0x5c));
    void (*0x70d0)(uint32_t, uint32_t) (r0, r1);
    r1 = *((sp + 0x18c));
    *((r1 + 4)) = r0;
    r1 = *((sp + 0x18c));
    r3 = *((r1 + 0x14));
    r1 = r0;
    r0 = r3;
    void (*0x6fb0)(uint32_t, uint32_t, uint32_t) (r0, r1, r3);
    r1 = *((sp + 0x18c));
    *((r1 + 0x20)) = r0;
    *(sp) = r0;
    r1 = *((r4 + 0x58));
    r0 = *((r4 + 0x54));
    void (*0x6ed0)(uint32_t, uint32_t) (r0, r1);
    r1 = *((sp + 0x18c));
    *((r1 + 0x10)) = r0;
    r1 = *((sp + 0x18c));
    r3 = *((r1 + 0x1c));
    r1 = r0;
    r0 = r3;
    void (*0x6fb0)(uint32_t, uint32_t, uint32_t) (r0, r1, r3);
    r1 = *((sp + 0x18c));
    r6 = r0;
    *((r1 + 0x28)) = r0;
    r0 = *((sp + 0x18c));
    r1 = *((r0 + 0x24));
    r0 = *(sp);
    void (*0x6ed0)(uint32_t, uint32_t) (r0, r1);
    r1 = r6;
    r0 = void (*0x6ed0)(uint32_t) (r1);
    void (*0x5e4c)(uint32_t, uint32_t) (r1, r0);
    r1 = *(0x470a);
    *((r1 + 4)) = r0;
    goto label_3;
}
