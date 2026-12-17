# PARS-16 CPU

A single-cycle, predicated 16-bit processor designed in [Digital](https://github.com/hneemann/Digital) for Computer Structure and Microprocessors at Sharif University of Technology.

**Amirali Akbari** · [Design and verification report](docs/PARS-16-Report.pdf)

## Run the circuit

1. Open [PARS16.dig](circuit/PARS16.dig) in Digital. The original XML is unchanged.
2. Run the embedded test cases from the test window. The [five standalone suites](tests/) contain the same 32 scenarios.
3. For manual stepping, set DBG_EN low, pulse CLK with RESET high and release RESET. PC_OUT should read 0 and IR_OUT should read 0x2887 for the saved ROM.
4. Apply six clock pulses. Expect PC_OUT = 6, IR_OUT = 0x33FF and FLAGS_OUT = 1. Stop clocking, raise DBG_EN and select R6 using DBG_RSEL = 6. Expect DBG_ROUT = 3. Resume with DBG_EN low.

## Architecture

An 8-bit PC addresses 256 instruction words. A separate 16-bit data address accesses dual-port RAM. A 13-bit control ROM decodes the four-bit opcode. The condition field can suppress register, flag and memory writes as well as a control transfer. R0 reads as zero and JAL links through R7.

## Reproduce the reference checks

Run `python3 tools/check.py` from this folder (Windows: `py -3 tools/check.py`). Python 3.9+ with the standard library is sufficient.

| Suite | Scenarios | Expected values checked |
|---|---:|---:|
| Reset and fetch | 3 | 20 |
| ISA | 16 | 23 |
| Array sum | 3 | 12 |
| Signed sort | 5 | 55 |
| Branch and link | 5 | 16 |

All 126 comparisons passed in the independent Python ISA model. It also checks that the embedded vectors match the external files after dropping comments and whitespace. It interprets only the test syntax used here. It does not simulate Digital wiring, timing or debug multiplexers. Hardware simulation results have not been recorded.

The processor and test suites come from the original course submission. The English report and Python reference checker were added for this repository.
