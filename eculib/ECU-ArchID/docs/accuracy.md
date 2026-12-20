# Accuracy on held-out reference code

Generated 2026-11-13 from the second half of each cpu_rec corpus file (the half never used for calibration).
Each file is cut into chunks of 8 KB, 32 KB and 128 KB (up to 6 chunks per size) and every chunk is analysed on its own.

| Corpus | Expected | 8 KB | 32 KB | 128 KB |
|:-|:-|:-|:-|:-|
| 68HC08 | hc08 | 0/1 | - | - |
| 68HC11 | hc11 | 0/1 | - | - |
| ARM64 | aarch64 | 4/6 | 5/5 | 1/1 |
| ARMeb | arm-be | 5/6 | 6/6 | 3/3 |
| ARMel | arm-le | 5/6 | 5/5 | 1/1 |
| ARMhf | thumb | 2/6 | 2/3 | - |
| AVR | avr | 6/6 | 3/3 | - |
| FR30 | fr | 6/6 | 2/2 | - |
| H8-300 | h8 | 6/6 | 2/2 | - |
| H8S | h8 | 4/5 | 1/1 | - |
| M32C | m16c | 6/6 | 2/2 | - |
| M32R | m32r | 6/6 | 1/1 | - |
| M68k | m68k | 5/6 | 6/6 | 2/2 |
| MIPSeb | mips-be | 6/6 | 6/6 | 2/2 |
| MIPSel | mips-le | 5/6 | 6/6 | 1/1 |
| MSP430 | msp430 | 6/6 | 3/4 | 1/1 |
| PIC18 | unknown | 2/2 | - | - |
| PPCeb | ppc-be | 6/6 | 6/6 | 1/1 |
| PPCel | ppc-le | 6/6 | 6/6 | 1/1 |
| RISC-V | riscv | 4/4 | 1/1 | - |
| RL78 | rl78 | 6/6 | 5/5 | 1/1 |
| RX | rx | 5/5 | 1/1 | - |
| SuperH | superh-le | 6/6 | 6/6 | 3/3 |
| TMS320C2x | unknown | 2/2 | - | - |
| V850 | v850 | 6/6 | 2/2 | - |
| X86 | x86 | 6/6 | 6/6 | 1/1 |
| X86-64 | x86 | 6/6 | 5/5 | 1/1 |
| Xtensa | unknown | 5/5 | 1/1 | - |
| Z80 | z80 | 0/1 | - | - |
| _words | unknown | 6/6 | 6/6 | 1/1 |

- Supported CPUs, 8 KB chunks: **89.8%** correct (123/137)
- Supported CPUs, 32 KB chunks: **97.8%** correct (88/90)
- Supported CPUs, 128 KB chunks: **100.0%** correct (19/19)
- CPUs not in the database: answered "unknown" in 23/23 chunks

## Reported confidence vs. observed accuracy (supported CPUs)

| Reported confidence | Chunks | Correct |
|:-|:-|:-|
| 90-100% | 187 | 100.0% |
| 75-90% | 21 | 100.0% |
| 50-75% | 16 | 100.0% |
| 25-50% | 6 | 100.0% |
| unknown | 16 | 0.0% |

## Mistakes

- ARMhf read as unknown: 5 chunk(s), sizes 8 KB, 32 KB, confidence up to 0%
- ARM64 read as unknown: 2 chunk(s), sizes 8 KB, confidence up to 0%
- 68HC08 read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
- 68HC11 read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
- ARMeb read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
- ARMel read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
- H8S read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
- M68k read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
- MIPSel read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
- MSP430 read as unknown: 1 chunk(s), sizes 32 KB, confidence up to 0%
- Z80 read as unknown: 1 chunk(s), sizes 8 KB, confidence up to 0%
