@ Status packet on UART1 TX = PA9 (pin 48, the LED pin).  Replaces LED pattern function f_2076.
@ Called once per 4 ms tick from the main loop (bl 0x2076 at 0x179c) with r0 = link struct
@ (0x200000e8) and r1 = control struct S (0x20000644).  Sends one 8-byte packet every 25 ticks
@ (100 ms, 10 Hz) at 19200 8N1:
@     A5 | state | batL | batH | link | flags | xor(state..flags) | 5A
@   state = S+0x42 (0 disarmed, 2 flying, 3 takeoff, 4 landing)
@   bat   = S+0x76 halfword = 4095 - avg ADC (V = (4046.9 - bat)/556.2); larger = lower battery
@   link  = link[3] (0 none, 1 RF, 2 UART)
@   flags = bit0 low-battery flag (0x2000001e), bit1 land latch (0x2000001d),
@           bit2 IMU calibrated (0x20000064 == 0)
@ UART1 clock is already enabled at reset (SCU PCLKEN0 bit 17), so no SCU write is needed.
@ Init (PAFUNC1 PA9 = TXD1, BRR = 2500 -> 48 MHz / (16*156.25) = 19200, CON1 BCS=1, CON0 TXEN)
@ is repeated harmlessly on every send.
        .syntax unified
        .thumb
        .text
        .global status_tx
        .thumb_func
status_tx:
        push    {r4, r5, r6, r7, lr}
        ldr     r2, L_cnt          @ tick counter (unused RAM byte, above the stack top 0x200009b0; RAM is 0x20000000-0x20001fff)
        ldrb    r3, [r2]
        adds    r3, #1
        cmp     r3, #25
        bcc     1f
        movs    r3, #0
1:      strb    r3, [r2]
        cmp     r3, #0
        bne     9f
        @ ---- init (idempotent)
        ldr     r4, L_gpio          @ GPIO
        ldr     r5, [r4, #0x28]          @ PAFUNC1 (PA[15:8])
        movs    r6, #0xF0
        bics    r5, r6
        movs    r6, #0x10                @ PA9 -> FUN1 = TXD1
        orrs    r5, r6
        str     r5, [r4, #0x28]
        ldr     r4, L_uart          @ UART1
        ldr     r5, L_brr
        str     r5, [r4, #0x10]          @ BRR
        movs    r5, #1
        lsls    r6, r5, #8
        str     r6, [r4, #4]             @ CON1: BCS = 001
        .ifdef  TX_INVERT
        movs    r6, #16
        lsls    r6, r6, #8
        orrs    r6, r5                   @ CON0 = TXP (bit12) | TXEN : inverted TX for the board's inverting LED driver
        str     r6, [r4, #0]
        .else
        str     r5, [r4, #0]             @ CON0: TXEN, 8 data bits, 1 stop, normal polarity
        .endif
        @ ---- gather
        movs    r6, #66
        ldrb    r2, [r1, r6]             @ state (S+0x42)
        movs    r6, #118
        ldrh    r3, [r1, r6]             @ battery value
        ldrb    r7, [r0, #3]             @ link mode
        ldr     r5, L_flags
        ldrb    r6, [r5, #2]             @ low flag
        ldrb    r5, [r5, #1]             @ land latch
        lsls    r5, r5, #1
        orrs    r6, r5
        ldr     r5, L_g64
        ldrh    r5, [r5]                 @ calibration counter
        cmp     r5, #0
        bne     2f
        movs    r5, #4
        orrs    r6, r5
2:      @ ---- word 1: A5 | state<<8 | bat<<16
        lsls    r5, r3, #16
        lsls    r4, r2, #8
        orrs    r5, r4
        movs    r4, #0xA5
        orrs    r5, r4
        @ ---- checksum = state ^ batL ^ batH ^ link ^ flags
        movs    r4, r2
        eors    r4, r3
        lsrs    r0, r3, #8
        eors    r4, r0
        eors    r4, r7
        eors    r4, r6
        uxtb    r4, r4
        @ ---- word 2: link | flags<<8 | xor<<16 | 5A<<24
        lsls    r6, r6, #8
        orrs    r6, r7
        lsls    r4, r4, #16
        orrs    r6, r4
        movs    r4, #0x5A
        lsls    r4, r4, #24
        orrs    r6, r4
        @ ---- send (TBW word writes: low byte first, 4 bytes per write)
        ldr     r4, L_tbw
        str     r5, [r4]
        movs    r7, #100
3:      subs    r7, #1                   @ ~8 us for the buffer to shift
        bne     3b
        str     r6, [r4]
9:      pop     {r4, r5, r6, r7, pc}

        .balign 4
        .org    0xA4                     @ literals at 0x211c (text starts at 0x2078); 0x2118 is a shared word: never written
L_cnt:   .word 0x20001f00
L_gpio:  .word 0x40000400
L_uart:  .word 0x40006400
L_brr:   .word 2500
L_flags: .word 0x2000001c
L_g64:   .word 0x20000064
L_tbw:   .word 0x40006420
