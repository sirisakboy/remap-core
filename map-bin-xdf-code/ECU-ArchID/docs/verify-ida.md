# Signature check with IDA

IDA decoded every example byte string of the architectures that Ghidra does not support.

**48 OK, 0 FAIL**

| Result | Arch | Bytes | IDA processor | Expected | IDA says |
|:-|:-|:-|:-|:-|:-|
| OK | c166 | `DB00` | c166 | rets | rets |
| OK | c166 | `CB00` | c166 | ret | ret |
| OK | c166 | `FB88` | c166 | reti | reti |
| OK | c166 | `DA001000` | c166 | calls | calls 0, STOTRAP |
| OK | c166 | `CA001000` | c166 | calla | calla cc_UC, STOTRAP |
| OK | c166 | `ECF4` | c166 | push | push r4 |
| OK | c166 | `FCF4` | c166 | pop | pop r4 |
| OK | hc11 | `39` | mc8 | rts | rts |
| OK | hc11 | `BD1234` | mc8 | jsr | jsr unk_1234 |
| OK | hc11 | `3C` | mc8 | pshx | pshx |
| OK | hc11 | `38` | mc8 | pulx | pulx |
| OK | hc11 | `CE1234` | mc8 | ldx | ldx #$1234 |
| OK | hc11 | `18CE1234` | mc8 | ldy | ldy #$1234 |
| OK | h8 | `5470` | h8 | rts | rts |
| OK | h8 | `5670` | h8 | rte | rte |
| OK | h8 | `5E001000` | h8 | jsr | jsr 0x1000:16 |
| OK | h8 | `6DF6` | h8 | push.w | push.w r6 |
| OK | h8 | `6D76` | h8 | pop.w | pop.w r6 |
| OK | rx | `02` | rx | rts | rts |
| OK | rx | `6704` | rx | rtsd | rtsd #4 |
| OK | rx | `6E7E` | rx | pushm | pushm r7-r14 |
| OK | rx | `6F7E` | rx | popm | popm r7-r14 |
| OK | rx | `391000` | rx | bsr.w | bsr.w unk_50 |
| OK | rx | `7F95` | rx | rte | rte |
| OK | rx | `240538` | rx | bgtu.b | bgtu.b unk_65 ; bra.w loc_62 |
| OK | rx | `6E7E` | rx | pushm | pushm r7-r14 |
| OK | rl78 | `D7` | rl78 | ret | RET |
| OK | rl78 | `61FC` | rl78 | reti | RETI |
| OK | rl78 | `FD3412` | rl78 | call | CALL unk_1234 |
| OK | rl78 | `AEF8` | rl78 | movw | MOVW AX, SP |
| OK | rl78 | `61F8` | rl78 | sknz | SKNZ |
| OK | rl78 | `61E8` | rl78 | skz | SKZ |
| OK | rl78 | `BDF2` | rl78 | movw | MOVW word_FFEF2, AX |
| OK | rl78 | `ADF2` | rl78 | movw | MOVW AX, word_FFEF2 |
| OK | k78k0 | `AF` | 78k0 | ret | ret |
| OK | k78k0 | `8F` | 78k0 | reti | reti |
| OK | k78k0 | `9A3412` | 78k0 | call | call !unk_1234 |
| OK | m32r | `1FCE` | m32r | jmp | jmp lr |
| OK | m32r | `2E7F` | m32r | push | push lr |
| OK | m32r | `2EEF` | m32r | pop | pop lr |
| OK | m32r | `FE000010` | m32r | bl | bl.l unk_70 |
| OK | m32r | `7000` | m32r | nop | nop |
| OK | fr | `9720` | fr | ret | ret |
| OK | fr | `9F20` | fr | ret:d | ret:D |
| OK | fr | `0F02` | fr | enter | enter #8 |
| OK | fr | `9F90` | fr | leave | leave |
| OK | fr | `1781` | fr | rp | st rp, @-r15 |
| OK | fr | `0781` | fr | rp | ld @r15+, rp |
