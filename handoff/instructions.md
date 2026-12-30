# Studying RISC-V Branch Prediction Through Trace Replay and Cycle Measurements

**Presenter’s handoff** · [Windows demo](../outputs/windows-fpga-demo/) · [Program this bitstream](../outputs/windows-fpga-demo/FPGA/edge_combined_three_pages.bit) · [Board design](../outputs/edge-combined/)

The question for the audience is **“If the predictor makes fewer mistakes, does the program finish sooner?”** Use Sensor first to show a repeat-run improvement. Use Line counter to show how extra jumps can cost more than the misses they avoid.

## 1. Prepare the laptop

1. [Download the repository ZIP](https://github.com/ksu-gitreaper807/riscv-branch-prediction/archive/refs/heads/main.zip) and extract it to a writable folder. Keep the whole tree together. The terminal imports Python files from the neighboring `outputs/edge-combined` directory.
2. Use Windows with Python 3.12 and the Python launcher (`py`). Install AMD Vivado with Artix-7 support and the board’s JTAG and USB serial drivers before the presentation. The tested Vivado version is 2025.2. Driver installation may require administrator access.
3. From PowerShell at the repository root, run the following. The offline check validates the bitstream checksum, catalog, source mappings, recorded metrics and local server. It never opens a COM port.

```powershell
cd .\outputs\windows-fpga-demo
py -3 -m pip install --user pyserial==3.5
py -3 -m serial.tools.list_ports -v
py -3 -B .\check_demo.py
```

The GitHub package uses the installed Python interpreter. The prepared presentation laptop also has a standalone desktop copy with its own Python runtime. On that laptop, use **RISC-V Presentation → FPGA demo** and skip Python installation. Choose one copy for the entire session so you can find the new logs.

## 2. Program and launch

1. Connect one **EDGE Artix-7 XC7A50T** board via the USB PROG/UART data cable and power it on. Put **SW5 down** for Rocket replay and **SW4 down** for manual steps. Close other serial monitors and release any open Vivado hardware target.
2. The launchers default to COM6 and the Vivado path below. If necessary, change the values in this PowerShell session. Start both commands from the same window so they inherit the overrides. With the defaults, double-clicking each launcher also works.

```powershell
$env:FPGA_DEMO_PORT = "COM6"
$env:FPGA_DEMO_VIVADO = "C:\AMDDesignTools\2025.2\Vivado\bin\vivado.bat"
& ".\PROGRAM FPGA.cmd"
# Wait for EDGE_PROGRAM_OK, then press a key to close the programming step.
& ".\START DEMO.cmd"
```

3. The [programmer](../outputs/windows-fpga-demo/FPGA/program.tcl) requires one JTAG target and one XC7A50T. It loads **edge_combined_three_pages.bit** into volatile configuration memory. Repeat after a power cycle. The older `direction_leds` image predates the three-page interface.
4. Put the terminal beside the browser at [127.0.0.1:8767](http://127.0.0.1:8767/). The serial link uses **115200 baud, 8 data bits, no parity, 1 stop bit**. The terminal owns that connection. The browser reads the terminal’s local state.

## 3. Run the demonstration

![EDGE board controls for the demo](../outputs/windows-fpga-demo/FPGA%20Controls.png)

| Control | What to show |
|---|---|
| SW5 down / up | Rocket trace replay / separate VexRiscv fuzzer. Keep down for both examples. |
| SW4 down / up | Step manually / advance automatically. The terminal’s M command changes its display mode. Move the physical switch too. |
| SW23, bottom | Advance one ready event. Wait for **Branch ready** before pressing again. |
| SW21, top | Prediction → Result → History → Prediction for the same event. Each new result starts on Prediction. |
| SW20, right | Switch Before ↔ After for the selected example. Wait until completion to save a full comparison. |
| SW22, center | Cancel or reset the current replay and return to the terminal menu. |
| D3 / D4 / D5 | Predicted taken / actually taken / direction miss. A lit D5 means the first two disagree. |
| Seven-segment display | Running count of direction misses in the current replay. |

### First minute — follow one branch

Choose **1** for Sensor. Point out the four panels showing C and assembly before and after. Press **SW23** once, wait for the result and press **SW21** twice. Use a third press to return to Prediction.

> “The laptop sends a recorded branch over UART. The FPGA predicts its direction, compares that guess with the recorded outcome and updates its predictor. The highlights connect this event to the C condition and the machine instruction. Prediction shows the guess, Result shows whether it was right, and History shows the recent outcomes used for future guesses.”

The assembly may branch when a C condition is false. For example, a reading below 128 takes the skip path. Read the highlighted branch direction before interpreting the C condition.

### Second minute — compare the sensor versions

Raise **SW4** to finish Before. Wait for **[PASS]**, open the Before trace JSON and point to an event’s program counter, prediction, actual direction and history. Press **SW20** once, let After finish, then open its JSON.

> “Both functions return 1,451 for the same 16 readings. The rewrite uses masks and unrolls the loop. It avoids all 18 misses on this input. It takes longer on the first run and fewer cycles on repeat.”

**Where AI fits.** A developer can give the function and its trace JSON to an AI reviewer, test a proposed rewrite for equivalent output, compile it, capture a fresh trace and measure again. This demonstration replays a previously selected pair. The [catalog](../outputs/windows-fpga-demo/data/catalog.json) uses the two `sensor-*-prior-trace.json` files. The separate [compiled Codex experiment](../outputs/windows-fpga-demo/Code/) has different counts. SW20 switches saved traces. It does not call AI or recompile code. The optional AI review button requires a configured Codex CLI and can send the trace and function for review. Leave it unused for the offline demo.

### Third minute — show the counterexample

Press **SW22**, select **2** for Line counter, keep **SW4 up**, and wait for completion. Press **SW20** to run After. The inverted loop adds a direct jump on 127 iterations.

> “Both versions count two newlines in 128 bytes. We saved six direction misses but executed 127 extra jumps. The result was slower on both runs. That is why we measure cycles separately.”

| Saved run | Conditional branches | Direct jumps | FPGA direction misses | Rocket first cycles | Rocket repeat cycles |
|---|---:|---:|---:|---:|---:|
| Sensor Before | 48 | 0 | 18 | 182 | 169 |
| Sensor After | 16 | 0 | 0 | 416 | 128 |
| Line Before | 128 | 0 | 7 | 1,088 | 1,033 |
| Line After | 128 | 127 | 1 | 1,196 | 1,157 |

The FPGA replays control transfers through Rocket predictor logic. Separate Rocket CPU simulations supply the cycle columns. UART delays and button presses do not measure CPU performance. The totals apply to these specific inputs and builds.

**Other terminal choices** include **3** to queue both pairs, **1b / 1a** or **2b / 2a** to start a particular phase, and **Q** at the menu to quit. After the last run, press SW22 before Q.

## 4. Find evidence or recover during the talk

- **No board available** — open [FPGA Controls.html](../outputs/windows-fpga-demo/FPGA%20Controls.html) locally for the recorded sensor walkthrough. Show the saved [Sensor packet JSON](../outputs/windows-fpga-demo/fpga-traces/Sensor%20packet.json) and [Line counter JSON](../outputs/windows-fpga-demo/fpga-traces/Line%20counter.json). Label these results as recorded.
- **New runs** — look beside the launchers for `fpga-demo-uart.txt` and `fpga-traces/<sensor-or-line>-<before-or-after>-<timestamp>.json`. Use completed runs. The input events live under `data/`.
- **JTAG target missing** — check board power, data cable, cable drivers and Vivado path. Disconnect other boards. Wait for `EDGE_PROGRAM_OK` before starting replay.
- **COM busy or no output** — close duplicate runners and serial monitors, confirm the port with Device Manager, and check SW5 is down. Relaunch from the shell with the correct port.
- **Steps run by themselves** — lower SW4. Press SW22 and select the example again. While idle the board can show a built-in trace. Wait for the terminal’s ready message.
- **Page frozen** — close older demo servers, restart the launcher and open the HTTP address above. Opening the comparison HTML as a local file gives a static view.
- **Separate fuzzer demonstration** — quit the runner, open a serial monitor at 115200 8N1 and raise SW5. See the [dual-mode notes](../outputs/edge-combined/README.md). Return SW5 down and close the monitor before launching replay again.

## 5. Rebuild or verify the hardware

From a Vivado-enabled shell at the repository root, run `cd outputs/edge-combined`, then `vivado -mode batch -source build.tcl`. The [build script](../outputs/edge-combined/build.tcl) reads the VHDL, Verilog, SystemVerilog and XDC files. The top is `edge_combined` and the part is `xc7a50tftg256-1`. Review timing and DRC reports under `build/`. The generated `build/edge_combined.bit` is separate from the published image. Use Vivado Hardware Manager to select a rebuilt file explicitly.

For the offline RTL regression, run `bash outputs/edge-combined/tests/run.sh` from the repository root in Linux or WSL with GHDL, Verilator 5, Python 3, Make and a C++ compiler. It tests simulated UART, LCD, LEDs, switches and buttons. A physical JTAG/UART check is still needed on a new laptop.

Published three-page bitstream SHA-256

```text
2d7ed79b2614849dedb32300969f05b514eaee5412487b27e0936f647e40e92f
```
