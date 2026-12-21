# EDGE Artix-7 branch predictor · Lab handoff

The team has loaded the bitstream onto the EDGE Artix-7 50T. Keep the board powered and the **USB PROG / UART** cable connected to the Arch laptop. The next check is to run both traces and save the board's replies.

## Run the first trace

1. Put `edge-vhdl-50t.zip` in `~/Downloads`. Open a terminal and run:

   ```bash
   cd ~/Downloads
   sudo pacman -S --needed python-pyserial unzip
   unzip -o edge-vhdl-50t.zip
   cd edge-vhdl
   python -m serial.tools.list_ports -v
   ```

2. Identify the board's FTDI USB-UART port. Set `PORT` to its device path below. Set **SW4 high** for automatic replay.

   ```bash
   PORT=/dev/ttyUSB1   # Replace with the board's UART port on this laptop
   set -o pipefail
   python host/replay.py "$PORT" examples/trace.json baseline-report.json --debug 2>&1 | tee baseline.log
   ```

3. Watch this terminal. Each `[UPLOAD ACK]` confirms the board received one branch. Each `[RESULT]` shows the prediction, actual outcome, hit or miss, and counter update. After the final input arrives, `[TRACE UPLOADED]` appears. Wait for **both** `[READBACK COMPLETE]` and `[REPORT SAVED]` before disconnecting.

## Demonstrate manual stepping

Set **SW4 low** and run the comparison trace in the same terminal:

```bash
python host/replay.py "$PORT" examples/candidate-trace.json candidate-report.json --debug --timeout 600 2>&1 | tee candidate.log
```

When **D10 lights**, press and release **SW21** once. Each press processes one waiting branch. D3 shows predicted taken, D4 actual taken, and D5 a miss. D6 and D8 show the updated two-bit counter, low bit first. SW4 can switch between manual and automatic during replay. The host resets history at the start of each run. Pressing SW22 during a live run aborts it.

| Run | Expected terminal result | Expected board display at completion |
|---|---|---|
| Original loop | 16 results, 10 misses | 10, D9 lit |
| Edited loop | 8 results, 2 misses | 02, D9 lit |

These totals passed in VHDL simulation. **Return the two JSON reports and both logs from the physical board** to document the lab result. The reports retain the full PC, source line, predictor state, and branch outcome for each event. The AI editing and Rocket rerun commands are in [README.txt](README.txt).

## If the console stalls

| Symptom | What to check |
|---|---|
| No serial port listed | Use the USB PROG / UART connector and a data-capable cable. Rerun the port listing. |
| Permission denied or device busy | Check `ls -l "$PORT"` and `id -nG` for access. Close serial monitors using the port. |
| Connected but no reset acknowledgement | Confirm the UART port and the loaded bitstream. If both FTDI interfaces appear, select the UART channel. |
| Upload acknowledged, waiting for result | In manual mode, wait for D10, then press and release SW21. Set SW4 high to advance automatically. |

## Reload only if the board loses its configuration

The build targets **xc7a50tftg256-1**. Vivado 2018.3 routed all 559 nets with zero DRC violations and met the 50 MHz clock constraint. The separate programming file is `edge_demo_50t.bit`. From the directory holding it:

```bash
echo 'e58cf7d4090300b2028e83cc20cd16373d63f69febbd5d44a2044f6c981f852c  edge_demo_50t.bit' | sha256sum -c -
openFPGALoader -c ft2232 --detect
```

After the checksum reports OK and detection shows **xc7a50t**, load into volatile FPGA memory with `openFPGALoader -c ft2232 edge_demo_50t.bit`. Return to the extracted project directory for UART replay.
