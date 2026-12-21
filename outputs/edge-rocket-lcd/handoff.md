# RocketConfig branch predictor on the EDGE 16×2 LCD

## Build and step

1. With the board powered off, fit an HD44780-compatible 16×2 parallel LCD to J7. Align pin 1 (VSS) on the module and connector. The design drives the eight data lines, RS and E. [EDGE pin assignments](https://allaboutfpga.com/edge-artix-7-fpga-kit-xdc-pin-details/)
2. Extract the ZIP. In a Vivado command prompt, enter the extracted `edge-rocket-lcd` directory and run `vivado -mode batch -source build.tcl`. The script targets `xc7a50tftg256-1` and checks post-route setup and hold timing before writing `build/edge_rocket_lcd.bit`. Bitstream generation requires Vivado with synthesis and implementation. Vivado Lab Edition can program a built image.
3. Program the file through Vivado Hardware Manager, or use `openFPGALoader -c ft2232 build/edge_rocket_lcd.bit` on the Arch laptop with the board connected.
4. Set **SW3 low** for the baseline and **SW4 low** for the menu. Press and release SW22 to reset. Press and release SW21 once per page. Holding the button holds the page. SW3 high at reset selects the shorter built-in trace.

### Walk through the first baseline branch

| SW21 press | LCD row 1 | LCD row 2 | What to ask |
|---|---|---|---|
| 1 | `#01 008000000C:1` | `PRED: NOT TAKEN` | Which way does Rocket expect this branch to go? |
| 2 | `DIR: BHT` | `TARGET: NONE` | Which hardware supplied the direction? Was a destination available? |
| 3 | `H:00000000 I:003` | `BTB LOOKUP: MISS` | Which history and table entry did Rocket read? Did the BTB recognize the fetch address? |
| 4 | `NO PRIOR TRAINER` | `I:003 UNTRAINED` | Has a conditional branch trained this entry since reset? |
| 5 | `#01 008000000C:1` | `P:N A:T MISS` | Now reveal the outcome. The actual taken branch trains entry 003. |
| 6 | `#01 008000000C:1` | `NO TARGET GUESS` | Did Rocket have a destination for this taken branch? |

The next press shows the prediction for the next available record. Its actual outcome stays hidden until its fifth press. The identity line gives the event number in hex (modulo 256), the full 39-bit fetch address in hex, and the slot of the instruction's final 16-bit parcel (0 or 1). Repeated visits to the same lookup can have different event numbers. The host report also retains the instruction PC. **H** is the eight-bit lookup history, newest at left; **I** is the 9-bit table index in hex.

For a conditional branch, the branch history table (BHT) supplies the direction. A jump, call or return is always taken. The target page distinguishes an address supplied by the branch target buffer (BTB), the return-address stack (RAS), or no target prediction. The final check can show `TARGET CORRECT`, `TARGET WRONG`, `NO TARGET GUESS`, `TARGET UNCHECKED` (address predicted but trace omits the actual target), or `FALL-THROUGH` when the branch actually continues sequentially.

Press 5 resolves the event once. Only then do the LEDs, miss total and UART publish the result. The seven-segment display counts direction misses modulo 100. At the end of a trace SW21 alternates between the final result and target check. **SW4 high** bypasses the menu and resolves approximately two records per second, showing the ID and direction result. Switching to automatic mode while inspecting a prediction completes that event once. Set SW4 low to resume the menu.

## Stream a trace and collect the results

From the extracted folder, with SW4 low, run the following on the computer connected to the board. Substitute its USB serial device (for example COM5 on Windows).

```sh
python3 -m pip install pyserial
python3 replay.py /dev/ttyUSB1 examples/trace.json report.json
```

On managed Arch Linux installations, install the system package `python-pyserial` or use a virtual environment for pip. The script resets the predictor, waits for each record's upload acknowledgement, then reads its result when you reach the fifth page. You can inspect the sixth page while the host queues the next record. D10 lights when a record is pending. Set SW4 high for automatic readback. Use the replay script bundled here for the Rocket image. It sends the fetch address, event kind, instruction slot, outcome and optional target. Each result includes the FPGA's pre-branch history, selected index, direction, BTB hit and predicted target when available. Raw PC and any source annotations are retained in the JSON.

To see the different prediction sources in one session, run:

```sh
python3 replay.py /dev/ttyUSB1 examples/prediction-sources.json sources-report.json --timeout 600
```

This illustrative input includes a conditional branch, call, return and indirect jump. Watch the return use the RAS. At event #05 the jump direction is a hit, the BTB supplies a destination, and the target check reports `TARGET WRONG`.

### See two branches share a BHT entry

With SW4 low, use the bundled client to stream the six-event teaching trace.

```sh
python3 replay.py /dev/ttyUSB1 examples/bht-last-trainer.json trainer-report.json --timeout 600
```

On page 4, **LAST** is the hexadecimal instruction PC of the conditional branch that most recently trained this particular BHT entry, captured when the current prediction was made. **SAME** or **DIFFERENT** compares that PC with the current branch's PC. Either outcome trains the entry, including a correct prediction that leaves its direction bit unchanged. A fresh session or board reset clears all trainer records.

| Trace event | Page 4 | Reason |
|---|---|---|
| #01 | `NO PRIOR TRAINER` | The BHT starts cold. |
| #02 | `LAST: 008000000C` / `I:003 SAME` | The same branch has visited the same entry before. |
| #03 | `BHT TRAINER: N/A` | This unconditional jump leaves the trainer record alone. |
| #04 | `LAST: 008000000C` / `I:003 DIFFERENT` | The current PC is 0x8000200C. Both conditional branches map to entry 003. |
| #05 | `LAST: 008000200C` / `I:003 SAME` | Event #04 has now trained the entry. |
| #06 | `LAST: 008000200C` / `I:003 DIFFERENT` | The original branch returns and sees the other branch's update. |

The trace keeps both conditional outcomes not taken, so these shared entries still predict correctly. Use page 5 to see whether sharing actually produced a miss. Automatic replay maintains the same trainer records. For a board-only example, choose the shorter built-in trace with SW3 high and reset. At event #06, page 4 shows `LAST: 0080000014` and `I:005 SAME`.

The bundled client puts instruction length into previously unused request bits. This lets the LCD reconstruct the instruction start even for a four-byte branch crossing a fetch boundary. With a legacy client, `END:` shows the address of the final 16-bit parcel, and `SAME END` or `DIFF END` compares those addresses. The serial response format is unchanged.

The two built-in trace examples carry target addresses. Earlier RV64I traces with just `pc` and `taken` also replay the direction predictor. Add a hexadecimal `target` for target allocation and checking. For calls and returns set `kind` to `call` or `return`. The other supported kinds are `jump` and the default `branch`. Set `length` to 2 or 4 for compressed or mixed-width code. The legacy default assumes a word-aligned four-byte instruction. For a halfword-offset PC the script requires an explicit length. The fetch packet is four bytes wide. Supply its actual `fetch_pc` when available. Otherwise the script derives the aligned packet containing the instruction's last 16-bit parcel.

## What matches Rocket

The predictor is the BTB module and memory generated by the desktop Chipyard RocketConfig (rocket-chip revision `ece7b9ad544b07df39cd13b6fd7236562a26355d`). It includes a 28-entry BTB, a 512×1 direction table, eight global history bits and a six-entry return-address stack. Two observation ports on BTB.sv expose the actual table read address and the return-target multiplexer selection. History and prediction use Rocket's existing outputs. [Rocket source at this revision](https://github.com/chipsalliance/rocket-chip/blob/ece7b9ad544b07df39cd13b6fd7236562a26355d/src/main/scala/rocket/BTB.scala)

The prediction page issues one control-flow record. The harness takes the lookup snapshot, supplies the speculative direction to Rocket, waits for the result page in manual mode, resolves the outcome against that snapshot and allows the target update to finish. For a conditional branch P displays the BHT direction bit. Jumps, calls and returns have taken direction. The raw table address remains observable on each lookup. A matching return-stack entry or a taken BTB hit can supply a predicted target.

Each session starts cold. A retirement-only trace omits wrong-path fetches, overlapping instructions, predictor state from before the captured region and frontend redirects. Those inputs affect a running CPU. The displayed results therefore describe this serialized replay of the actual predictor block. Cycle-for-cycle agreement with a full CPU run would require its fetch and update signals.

## Verification

With GHDL, Verilator 5, Python 3 and a C++ compiler available, run `bash tests/run.sh`. The test connects the production UART client to the simulated board's serial pins and decodes the physical LCD bus. It checks manual and automatic stepping, holding a button, reset, both built-in traces, live replay, history hashing, target readback, call/return stack behavior and an instruction crossing a fetch packet boundary. The simulation measured 12 direction misses in 16 baseline events and 5 in 8 candidate events. Physical board behavior and post-route timing require the Vivado build and board check above.
