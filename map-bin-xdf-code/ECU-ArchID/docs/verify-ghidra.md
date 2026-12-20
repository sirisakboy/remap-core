# Signature check with Ghidra

Ghidra 12.1.2 decoded every example byte string of the architectures verified with Ghidra.

**189 OK, 0 FAIL** (48 patterns belong to IDA-verified architectures, see verify-ida.md)

| Result | Arch | Bytes | Ghidra language | Expected | Ghidra says |
|:-|:-|:-|:-|:-|:-|
| OK | superh-be | `000B0009` | SuperH:BE:32:SH-2A | rts | rts ; nop |
| OK | superh-be | `4F22` | SuperH:BE:32:SH-2A | sts.l | sts.l pr,@-r15 |
| OK | superh-be | `4F26` | SuperH:BE:32:SH-2A | lds.l | lds.l @r15+,pr |
| OK | superh-be | `2FE6` | SuperH:BE:32:SH-2A | mov.l r14,@-r15 | mov.l r14,@-r15 |
| OK | superh-be | `6EF3` | SuperH:BE:32:SH-2A | mov r15,r14 | mov r15,r14 |
| OK | superh-be | `6EF6` | SuperH:BE:32:SH-2A | mov.l @r15+,r14 | mov.l @r15+,r14 |
| OK | superh-be | `410B0009` | SuperH:BE:32:SH-2A | jsr | jsr @r1 ; nop |
| OK | superh-be | `002B0009` | SuperH:BE:32:SH-2A | rte | rte ; nop |
| OK | superh-be | `006B` | SuperH:BE:32:SH-2A | rts/n | rts/n |
| OK | superh-be | `414B` | SuperH:BE:32:SH-2A | jsr/n | jsr/n @r1 |
| OK | superh-be | `017B` | SuperH:BE:32:SH-2A | rtv/n | rtv/n r1 |
| OK | superh-le | `0B000900` | SuperH4:LE:32:default | rts | rts ; nop |
| OK | superh-le | `224F` | SuperH4:LE:32:default | sts.l | sts.l PR,@-r15 |
| OK | superh-le | `264F` | SuperH4:LE:32:default | lds.l | lds.l @r15+,PR |
| OK | superh-le | `E62F` | SuperH4:LE:32:default | mov.l r14,@-r15 | mov.l r14,@-r15 |
| OK | superh-le | `F36E` | SuperH4:LE:32:default | mov r15,r14 | mov r15,r14 |
| OK | superh-le | `F66E` | SuperH4:LE:32:default | mov.l @r15+,r14 | mov.l @r15+,r14 |
| OK | superh-le | `0B410900` | SuperH4:LE:32:default | jsr | jsr @r1 ; nop |
| OK | v850 | `7F00` | V850:LE:32:default | jmp [lp] | jmp [lp] |
| OK | v850 | `031E10007F00` | V850:LE:32:default | addi | addi 0x10,sp,sp ; jmp [lp] |
| OK | v850 | `23FF0D00` | V850:LE:32:default | ld.w | ld.w 0xc[sp],lp |
| OK | v850 | `63FF0D00` | V850:LE:32:default | st.w | st.w lp,0xc[sp] |
| OK | v850 | `66063F00` | V850:LE:32:default | dispose | dispose 0x13,{ lp },[lp] |
| OK | v850 | `84070180` | V850:LE:32:default | prepare | prepare { r24 },0x2 |
| OK | v850 | `80FF1000` | V850:LE:32:default | jarl | jarl 0x00001010,lp |
| OK | v850 | `E0076001` | V850:LE:32:default | di | di |
| OK | v850 | `E0876001` | V850:LE:32:default | ei | ei |
| OK | v850 | `E0074001` | V850:LE:32:default | reti | reti |
| OK | v850 | `E62F2000` | V850:LE:32:default | ldsr | ldsr r6,PSW |
| OK | v850 | `E5574000` | V850:LE:32:default | stsr | stsr PSW,r10 |
| OK | v850 | `E00210000000` | V850:LE:32:default | jr | jr 0x00001010 |
| OK | v850 | `FF0210000000` | V850:LE:32:default | jarl | jarl 0x00001010,lp |
| OK | v850 | `E62F2008` | RH850:LE:32:default | ldsr | ldsr r6,PSW,0x1 |
| OK | v850 | `E5574008` | RH850:LE:32:default | stsr | stsr PSW,r10,0x1 |
| OK | v850 | `1F00` | RH850:LE:32:default | syncp | syncp |
| OK | v850 | `E0074801` | RH850:LE:32:default | eiret | eiret |
| OK | v850 | `E0074A01` | RH850:LE:32:default | feret | feret |
| OK | ppc-be | `4E800020` | PowerPC:BE:32:default | blr | blr |
| OK | ppc-be | `7C0802A6` | PowerPC:BE:32:default | mfspr r0,LR | mfspr r0,LR |
| OK | ppc-be | `7C0803A6` | PowerPC:BE:32:default | mtspr LR,r0 | mtspr LR,r0 |
| OK | ppc-be | `9421FFF0` | PowerPC:BE:32:default | stwu r1 | stwu r1,-0x10(r1) |
| OK | ppc-be | `80010014` | PowerPC:BE:32:default | lwz r0 | lwz r0,0x14(r1) |
| OK | ppc-be | `90010014` | PowerPC:BE:32:default | stw r0 | stw r0,0x14(r1) |
| OK | ppc-be | `4E800421` | PowerPC:BE:32:default | bctrl | bctrl |
| OK | ppc-be | `4C00012C` | PowerPC:BE:32:default | isync | isync |
| OK | ppc-be | `48000011` | PowerPC:BE:32:default | bl | bl 0x00001010 |
| OK | ppc-vle | `0004` | PowerPC:BE:64:VLE-32addr | se_blr | se_blr |
| OK | ppc-vle | `182106F00080` | PowerPC:BE:64:VLE-32addr | e_stwu | e_stwu r1,-0x10(r1) ; se_mflr r0 |
| OK | ppc-vle | `008054010014` | PowerPC:BE:64:VLE-32addr | se_mflr | se_mflr r0 ; e_stw r0,0x14(r1) |
| OK | ppc-vle | `500100140090` | PowerPC:BE:64:VLE-32addr | e_lwz | e_lwz r0,0x14(r1) ; se_mtlr r0 |
| OK | ppc-vle | `1C2100100004` | PowerPC:BE:64:VLE-32addr | e_add16i | e_add16i r1,r1,0x10 ; se_blr |
| OK | ppc-vle | `0080` | PowerPC:BE:64:VLE-32addr | se_mflr | se_mflr r0 |
| OK | ppc-vle | `0090` | PowerPC:BE:64:VLE-32addr | se_mtlr | se_mtlr r0 |
| OK | ppc-vle | `182106F0` | PowerPC:BE:64:VLE-32addr | e_stwu | e_stwu r1,-0x10(r1) |
| OK | ppc-vle | `54010014` | PowerPC:BE:64:VLE-32addr | e_stw r0 | e_stw r0,0x14(r1) |
| OK | ppc-vle | `50010014` | PowerPC:BE:64:VLE-32addr | e_lwz r0 | e_lwz r0,0x14(r1) |
| OK | ppc-vle | `78000011` | PowerPC:BE:64:VLE-32addr | e_bl | e_bl 0x00001010 |
| OK | ppc-vle | `1C210010` | PowerPC:BE:64:VLE-32addr | e_add16i | e_add16i r1,r1,0x10 |
| OK | ppc-le | `2000804E` | PowerPC:LE:32:default | blr | blr |
| OK | ppc-le | `A602087C` | PowerPC:LE:32:default | mfspr r0,LR | mfspr r0,LR |
| OK | ppc-le | `A603087C` | PowerPC:LE:32:default | mtspr LR,r0 | mtspr LR,r0 |
| OK | ppc-le | `F0FF2194` | PowerPC:LE:32:default | stwu r1 | stwu r1,-0x10(r1) |
| OK | tricore | `0090` | tricore:LE:32:tc29x | ret | ret |
| OK | tricore | `D9AAE0FF` | tricore:LE:32:tc29x | lea a10 | lea a10,[a10]-0x20 |
| OK | tricore | `0D008001` | tricore:LE:32:tc29x | ret | ret |
| OK | tricore | `0D00C001` | tricore:LE:32:tc29x | rfe | rfe |
| OK | tricore | `0D00C004` | tricore:LE:32:tc29x | isync | isync |
| OK | tricore | `0D008004` | tricore:LE:32:tc29x | dsync | dsync |
| OK | tricore | `0D000002` | tricore:LE:32:tc29x | svlcx | svlcx |
| OK | tricore | `6D000800` | tricore:LE:32:tc29x | call | call 0x00001010 |
| OK | tricore | `61000800` | tricore:LE:32:tc29x | fcall | fcall 0x00001010 |
| OK | m16c | `7CF204` | M16C/60:LE:16:default | enter | ENTER #0x4 |
| OK | m16c | `F3` | M16C/60:LE:16:default | rts | RTS |
| OK | m16c | `7DF2` | M16C/60:LE:16:default | exitd | EXITD |
| OK | m16c | `EC06` | M16C/60:LE:16:default | pushm | PUSHM ( A1 SB ) |
| OK | m16c | `ED60` | M16C/60:LE:16:default | popm | POPM ( A1 SB ) |
| OK | m16c | `F51000` | M16C/60:LE:16:default | jsr.w | JSR.W 0x001011 |
| OK | m16c | `FD001000` | M16C/60:LE:16:default | jsr.a | JSR.A 0x001000 |
| OK | m16c | `EB64` | M16C/60:LE:16:default | fset i | FSET I |
| OK | m16c | `EB65` | M16C/60:LE:16:default | fclr i | FCLR I |
| OK | m32c | `EC04` | M16C/80:LE:16:default | enter | ENTER #0x4 |
| OK | m32c | `DF` | M16C/80:LE:16:default | rts | RTS |
| OK | m32c | `CD001000` | M16C/80:LE:16:default | jsr.a | JSR.A 0x001000 |
| OK | m32c | `CF1000` | M16C/80:LE:16:default | jsr.w | JSR.W 0x001011 |
| OK | arm-le | `1EFF2FE1` | ARM:LE:32:v7 | bx lr | bx lr |
| OK | arm-le | `00482DE9` | ARM:LE:32:v7 | stmdb sp! | stmdb sp!,{r11,lr} |
| OK | arm-le | `0088BDE8` | ARM:LE:32:v7 | ldmia sp! | ldmia sp!,{r11,pc} |
| OK | arm-le | `04E02DE5` | ARM:LE:32:v7 | str lr | str lr,[sp,#-0x4]! |
| OK | arm-le | `04F09DE4` | ARM:LE:32:v7 | ldr pc | ldr pc,[sp],#0x4 |
| OK | arm-le | `020000EB` | ARM:LE:32:v7 | bl | bl 0x00001010 |
| OK | arm-be | `E12FFF1E` | ARM:BE:32:v7 | bx lr | bx lr |
| OK | arm-be | `E92D4800` | ARM:BE:32:v7 | stmdb sp! | stmdb sp!,{r11,lr} |
| OK | arm-be | `E8BD8800` | ARM:BE:32:v7 | ldmia sp! | ldmia sp!,{r11,pc} |
| OK | arm-be | `EB000002` | ARM:BE:32:v7 | bl | bl 0x00001010 |
| OK | thumb | `7047` | ARM:LE:32:Cortex | bx lr | bx lr |
| OK | thumb | `10B5` | ARM:LE:32:Cortex | push | push {r4,lr} |
| OK | thumb | `10BD` | ARM:LE:32:Cortex | pop | pop {r4,pc} |
| OK | thumb | `2DE9F041` | ARM:LE:32:Cortex | push | push {r4,r5,r6,r7,r8,lr} |
| OK | thumb | `BDE8F081` | ARM:LE:32:Cortex | pop | pop.w {r4,r5,r6,r7,r8,pc} |
| OK | thumb | `00F008F8` | ARM:LE:32:Cortex | bl | bl 0x00001014 |
| OK | aarch64 | `C0035FD6` | AARCH64:LE:64:v8A | ret | ret |
| OK | aarch64 | `FD7BBFA9` | AARCH64:LE:64:v8A | stp x29,x30 | stp x29,x30,[sp, #-0x10]! |
| OK | aarch64 | `FD030091` | AARCH64:LE:64:v8A | mov x29,sp | mov x29,sp |
| OK | aarch64 | `04000094` | AARCH64:LE:64:v8A | bl | bl 0x00001010 |
| OK | m68k | `4E75` | 68000:BE:32:default | rts | rts |
| OK | m68k | `4E56FFF0` | 68000:BE:32:default | link | link.w A6,-0x10 |
| OK | m68k | `4E5E` | 68000:BE:32:default | unlk | unlk A6 |
| OK | m68k | `48E73F3E` | 68000:BE:32:default | movem.l | movem.l {  A6 A5 A4 A3 A2 D7 D6 D5 D4 D3 D2},-(SP) |
| OK | m68k | `4CDF7CFC` | 68000:BE:32:default | movem.l | movem.l (SP)+,{  D2 D3 D4 D5 D6 D7 A2 A3 A4 A5 A6} |
| OK | m68k | `4EB900001000` | 68000:BE:32:default | jsr | jsr 0x00001000.l |
| OK | m68k | `61000010` | 68000:BE:32:default | bsr.w | bsr.w 0x00001012 |
| OK | m68k | `4E73` | 68000:BE:32:default | rte | rte |
| OK | hc12 | `3D` | HCS-12:BE:24:default | rts | RTS |
| OK | hc12 | `0A` | HCS-12:BE:24:default | rtc | RTC |
| OK | hc12 | `161234` | HCS-12:BE:24:default | jsr | JSR 0x1234 |
| OK | hc12 | `4A123401` | HCS-12:BE:24:default | call | CALL 0x1234, 0x1 |
| OK | hc12 | `1BF0` | HCS-12:BE:24:default | leas | LEAS 0x0, SP |
| OK | hc12 | `CE1234` | HCS-12:BE:24:default | ldx | LDX #0x1234 |
| OK | hc12 | `1B9C` | HCS-12:BE:24:default | leas | LEAS -0x4, SP |
| OK | hc12 | `EC82` | HCS-12:BE:24:default | ldd | LDD 0x2, SP |
| OK | hc12 | `6C82` | HCS-12:BE:24:default | std | STD 0x2, SP |
| OK | hc12 | `180B010800` | HCS-12:BE:24:default | movb | MOVB #0x1,0x800 |
| OK | hc12 | `180312340800` | HCS-12:BE:24:default | movw | MOVW #0x1234,0x800 |
| OK | hc12 | `18F61234` | HCS-12X:BE:24:default | gldab | GLDAB 0x1234 |
| OK | hc12 | `18200010` | HCS-12:BE:24:default | lbra | LBRA 0x001014 |
| OK | hc12 | `18260010` | HCS-12:BE:24:default | lbne | LBNE 0x001014 |
| OK | hc12 | `18B61234` | HCS-12X:BE:24:default | gldaa | GLDAA 0x1234 |
| OK | hc12 | `18FC1234` | HCS-12X:BE:24:default | gldd | GLDD 0x1234 |
| OK | hc08 | `81` | HCS08:BE:16:default | rts | RTS |
| OK | hc08 | `CD1234` | HCS08:BE:16:default | jsr | JSR 0x1234 |
| OK | hc08 | `8B` | HCS08:BE:16:default | pshh | PSHH |
| OK | hc08 | `8A` | HCS08:BE:16:default | pulh | PULH |
| OK | hc08 | `A7FC` | HCS08:BE:16:default | ais | AIS #-0x4 |
| OK | hc08 | `451234` | HCS08:BE:16:default | ldhx | LDHX #0x1234 |
| OK | i8051 | `22` | 8051:BE:16:default | ret | RET |
| OK | i8051 | `121234` | 8051:BE:16:default | lcall | LCALL 0x1234 |
| OK | i8051 | `901234` | 8051:BE:16:default | mov dptr | MOV DPTR,#0x1234 |
| OK | i8051 | `C0E0` | 8051:BE:16:default | push | PUSH A |
| OK | i8051 | `D0E0` | 8051:BE:16:default | pop | POP A |
| OK | i8051 | `C0D0` | 8051:BE:16:default | push | PUSH PSW |
| OK | i8051 | `D0D0` | 8051:BE:16:default | pop | POP PSW |
| OK | mcs96 | `F0` | MCS96:LE:16:default | ret | RET |
| OK | mcs96 | `EF1000` | MCS96:LE:16:default | lcall | LCALL 0x1013 |
| OK | mcs96 | `C81C` | MCS96:LE:16:default | push | PUSH RW1C |
| OK | mcs96 | `CC1C` | MCS96:LE:16:default | pop | POP RW1C |
| OK | mcs96 | `F2` | MCS96:LE:16:default | pushf | PUSHF |
| OK | mcs96 | `F3` | MCS96:LE:16:default | popf | POPF |
| OK | avr | `0895` | avr8:LE:16:default | ret | ret |
| OK | avr | `1895` | avr8:LE:16:default | reti | reti |
| OK | avr | `0E941000` | avr8:LE:16:default | call | call 0x20 |
| OK | avr | `0F93` | avr8:LE:16:default | push | push R16 |
| OK | avr | `0F91` | avr8:LE:16:default | pop | pop R16 |
| OK | msp430 | `3041` | TI_MSP430:LE:16:default | ret | RET |
| OK | msp430 | `0013` | TI_MSP430:LE:16:default | reti | RETI |
| OK | msp430 | `B0120010` | TI_MSP430:LE:16:default | call | CALL #0x1000 |
| OK | msp430 | `0A12` | TI_MSP430:LE:16:default | push | PUSH.W R10 |
| OK | msp430 | `3A41` | TI_MSP430:LE:16:default | pop | POP.W R10 |
| OK | msp430 | `1001` | TI_MSP430X:LE:32:default | reta | RETA @SP+ |
| OK | msp430 | `B0130010` | TI_MSP430X:LE:32:default | calla | CALLA #0x00001000 |
| OK | mips-be | `03E00008` | MIPS:BE:32:default | jr ra | jr ra |
| OK | mips-be | `27BDFFE0` | MIPS:BE:32:default | addiu sp,sp | addiu sp,sp,-0x20 |
| OK | mips-be | `AFBF001C` | MIPS:BE:32:default | sw ra | sw ra,0x1c(sp) |
| OK | mips-be | `8FBF001C` | MIPS:BE:32:default | lw ra | lw ra,0x1c(sp) |
| OK | mips-be | `0C000400` | MIPS:BE:32:default | jal | jal 0x00001000 |
| OK | mips-le | `0800E003` | MIPS:LE:32:default | jr ra | jr ra |
| OK | mips-le | `E0FFBD27` | MIPS:LE:32:default | addiu sp,sp | addiu sp,sp,-0x20 |
| OK | mips-le | `1C00BFAF` | MIPS:LE:32:default | sw ra | sw ra,0x1c(sp) |
| OK | mips-le | `1C00BF8F` | MIPS:LE:32:default | lw ra | lw ra,0x1c(sp) |
| OK | riscv | `67800000` | RISCV:LE:32:RV32GC | ret | ret |
| OK | riscv | `8280` | RISCV:LE:32:RV32GC | ret | ret |
| OK | riscv | `130101FF` | RISCV:LE:32:RV32GC | addi sp,sp | addi sp,sp,-0x10 |
| OK | x86 | `C3` | x86:LE:32:default | ret | RET |
| OK | x86 | `5589E5` | x86:LE:32:default | push ebp | PUSH EBP ; MOV EBP,ESP |
| OK | x86 | `558BEC` | x86:LE:32:default | push ebp | PUSH EBP ; MOV EBP,ESP |
| OK | x86 | `83EC10` | x86:LE:32:default | sub esp | SUB ESP,0x10 |
| OK | x86 | `8BFF55` | x86:LE:32:default | mov edi,edi | MOV EDI,EDI ; PUSH EBP |
| OK | x86 | `8B442404` | x86:LE:32:default | MOV EAX | MOV EAX,dword ptr [ESP + 0x4] |
| OK | x86 | `83C410` | x86:LE:32:default | ADD ESP | ADD ESP,0x10 |
| OK | x86 | `4883EC28` | x86:LE:64:default | SUB RSP | SUB RSP,0x28 |
| OK | x86 | `4883C428` | x86:LE:64:default | ADD RSP | ADD RSP,0x28 |
| OK | x86 | `48895C2408` | x86:LE:64:default | MOV qword ptr [RSP | MOV qword ptr [RSP + 0x8],RBX |
| OK | z80 | `C9` | z80:LE:16:default | ret | RET |
| OK | z80 | `CD3412` | z80:LE:16:default | call | CALL 0x1234 |
| OK | z80 | `DDE5` | z80:LE:16:default | push ix | PUSH IX |
| OK | z80 | `DDE1` | z80:LE:16:default | pop ix | POP IX |
| OK | m6502 | `60` | 6502:LE:16:default | rts | RTS |
| OK | m6502 | `203412` | 6502:LE:16:default | jsr | JSR 0x1234 |
| OK | m6502 | `A912` | 6502:LE:16:default | lda | LDA #0x12 |
| OK | m6502 | `8D3412` | 6502:LE:16:default | sta | STA 0x1234 |
