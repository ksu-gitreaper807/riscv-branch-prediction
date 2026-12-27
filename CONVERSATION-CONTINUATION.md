# Windows FPGA demo continuation

Recorded user and assistant messages. Local paths and machine identifiers are redacted. Tool output and internal messages are omitted.

## Assistant

I’ll read the archive from start to finish, then check the checkout against the final decisions and follow up on any clearly unfinished work.

## Assistant

The archive ends with the transcript update, which is already committed. The latest project records still list the SW5 design’s Vivado build and board test as pending. I’ll check whether this checkout can run the build and recheck the saved results.

## Assistant

I read the full archive. The original chat finished publishing the paper, poster materials, and experiment evidence. The continuation ended while appending its transcript to `CONVERSATION.md`. That update is already committed as `00ea386`, and the clean checkout matches GitHub’s `main`. [Archived conversation](http[local path]

The final scope is **RISC-V branch prediction**, with line counting as the main experiment and input fuzzing as a secondary study. I reran the repository’s data audit. It confirmed that changing the loop exit cut direction misses from **7 to 1** but raised Rocket cycles from **1,088 to 1,196**. Grouping four bytes kept **7 misses** and lowered the count to **687 cycles**. The audit also passed for all 128 saved fuzzing trials and the physical sensor replay records. [Current paper](http[local path] · [Poster handoff](http[local path]

**The open engineering task is the SW5 dual-mode hardware build.** The saved simulation log confirms mode switching, UART, and LCD behavior. Generating `edge_combined.bit` still requires Vivado place-and-route for the XC7A50T, followed by a physical test of both modes. I checked Windows and WSL and found no Vivado installation. The checked-in Rocket LCD bitstream is the board-tested replay build. The combined design’s fuzzing mode uses brightness inputs, while the paper’s fuzzing results come from the separate newline-counting experiment. [Combined build guide](http[local path]

## User

generate bitsream
can you some how simulate it or anything like that

## Assistant

I’ll look for a way to build the combined SW5 bitstream for the XC7A50T and rerun the RTL simulation so we have a fresh test of both modes.

## Assistant

I found an open-source toolchain release that lists the exact `xc7a50tftg256-1` part. I’ll try its place-and-route flow alongside the simulation to see whether it can produce a bitstream here.

## User

use vivado

## Assistant

I’ll use Vivado for the bitstream and keep the RTL simulation as a separate check. I’ll look for an existing installation or installer first.

## Assistant

Vivado 2025.2 is installed under `[local path]`. I started the combined build with the repository’s Tcl script and will check the routed timing and design-rule reports before handing over the bitstream.

## Assistant

The RTL simulation passed both SW5 round trips, UART, and all six LCD pages. It also reproduced the fuzzer’s worst observed input at 27 versus 2 misses. Vivado has loaded the exact FPGA part and started synthesis.

## Assistant

Vivado has elaborated both cores and applied the board’s constraints. It’s optimizing the synthesized logic now. Placement and routing will determine whether the combined design meets 50 MHz.

## Assistant

Vivado finished synthesis and is placing the combined design on the 50T. This is the first build that will give us actual resource usage for the SW5 design.

## Assistant

Placement passed, and Vivado is routing the design now. I’ll check the final timing and design rules before copying the `.bit` file.

## Assistant

[Download `edge_combined.bit`] — built with **Vivado 2025.2** for your **EDGE Artix-7 XC7A50T**.

The routed design met **50 MHz** timing with **+2.924 ns setup slack** and **+0.048 ns hold slack**. It used **13,032 of 32,600 LUTs (40.0%)** and had **zero design-rule errors**. [Vivado reports and simulation results]

The RTL simulation passed two complete SW5 round trips, USB-UART, and all six LCD pages. The fuzzer reproduced **27 → 2 branch misses** and **398 → 336 cycles** on its highest-miss input.

Load the file through **Vivado Hardware Manager → Program Device**. **SW5 low** selects Rocket trace replay. **SW5 high** starts the VexRiscv input fuzzer. Physical board testing is still pending.

## User

can you upload edge_combined.bit to an simulation FPGA using and test both SW5 modes on the actual board? show me the UART output for both

also open vivado and show me the schematic

## Assistant

I’ll check whether Vivado can see the FPGA over JTAG and whether Windows exposes its UART port. I’ll also open Vivado and load the combined design’s schematic.

## User

no I am asking for a stimulation on a virtaul fpga

## Assistant

I’ll use the virtual FPGA testbench for both SW5 modes and capture the UART bytes it emits. I’ve opened Vivado and it’s loading the RTL schematic.

## Assistant

Both SW5 modes passed on the **virtual FPGA**. The testbench drove the combined RTL design and captured bytes from its simulated UART pin. The `.bit` file is for programming hardware. Vivado’s simulation flow uses RTL or a generated netlist. [AMD simulation guide](http[local path]

**SW5 low — Rocket replay.** The FPGA returned eight binary result packets. The host decoded **5 misses and 3 hits**. Here are the first miss and first hit.

```text
[RESULT] H=00000000 I=005 P=N A=T MISS
[RESULT] H=11111000 I=005 P=T A=T HIT
```

**SW5 high — VexRiscv input fuzzer.** The FPGA emitted this ASCII line.

```text
P=AAD49B4D M=1B/02 C=018E/0150
```

For input `AAD49B4D`, that’s **27 → 2 misses** and **398 → 336 cycles**. [Full UART capture with raw bytes]

I left **Vivado 2025.2** open on the **EDGE SW5 RTL** schematic. It shows the Rocket replay engine, the VexRiscv fuzzer, and the shared UART/LCD block.

![Vivado RTL schematic of the EDGE SW5 design]

## User

like can I see and use the virtual fpga

## Assistant

I’ll open an interactive virtual board with SW5, SW4, SW21, and SW22 controls, plus a live LCD and UART console. The controls will drive the same RTL simulator that produced the test results.

## Assistant

The virtual board is running. I’ll use the computer-use skill to open it in the browser and check that the controls update the LCD and UART console.

## Assistant

::browser-complete{title="Opened verified virtual FPGA"}

## Assistant

Yes. [Open the virtual FPGA](htt[local path] on this PC. I left it open in the browser with the LCD waiting for **SW21**.

- **SW21 · Step** walks through the predictor’s LCD pages.
- **Send trace over UART** runs the selected trace and prints each prediction, hit, and miss.
- **SW5 high** runs the VexRiscv fuzzer and shows its results on the LCD and in the UART console.
- **SW22 · Reset** restarts the active mode.

I tested both modes through the interface. The controls drive a live RTL simulation of the combined design.

## User

can you make the virtual FPGA look like my actual EDGE Artix-7 board, so I can flip the switches and press the buttons on the board itself and see the LEDs and LCD update?

## Assistant

I’ll use the EDGE board’s layout for the virtual controls, so you can flip the switches and press the buttons in place. The LEDs and LCD will keep reflecting the live RTL simulation.

## Assistant

::browser-complete{title="Verified photo-based board controls"}

## Assistant

::browser-complete{title="Opened interactive EDGE board"}

## Assistant

[Open your virtual EDGE Artix-7 board](htt[local path] The switches and buttons are now clickable directly on the board photo, and the LEDs and LCD update from the live RTL simulation. [Board photo and layout reference](http[local path]

- **SW21**, the upper blue button, steps through the predictor’s LCD pages.
- **SW22**, the center blue button, resets replay or restarts the fuzzer.
- **SW5** switches between replay and fuzzing. **SW4** selects manual or automatic replay. **SW3** selects the original or edited trace.

I tested both modes and left the board in manual replay, ready for your first **SW21** press.

## User

The FPGA is now connected
you may you computer use to show the demo

## Assistant

I’ll detect the connected FPGA and UART port, then load the combined bitstream and put the live demo output on screen.

## User

done

## Assistant

Vivado programmed the XC7A50T, and all eight Rocket predictions came back over COM6. I’ll put the live UART feed in a browser view so you can watch the fuzzer result arrive there too.

## User

done

## Assistant

::browser-complete{title="Displayed both FPGA hardware results"}

## Assistant

Both SW5 modes passed on your **physical EDGE Artix-7**. I programmed `edge_combined.bit` with Vivado and left the [hardware UART demo](htt[local path] open with both results.

| Switch | Result from COM6 |
|---|---|
| **SW5 low — Rocket replay** | 8 predictions, 5 misses, 3 hits |
| **SW5 high — VexRiscv fuzzer** | 27 → 2 misses and 398 → 336 cycles on input `AAD49B4D` |

The fuzzer sent `P=AAD49B4D M=1B/02 C=018E/0150`, matching the RTL simulation. [Download the hardware UART log]

## User

can you make sw23 the progression button instead of using sw21 for showing all hurestics and manual progression

## Assistant

I’ll give SW23 its own job: advance to the next branch. SW21 will cycle through the current branch’s heuristic pages. I’ll update the virtual board and rebuild the hardware bitstream with the same controls.

## Assistant

::browser-complete{title="Checked virtual board availability"}

## Assistant

::browser-complete{title="Verified separate virtual board buttons"}

## Assistant

The virtual board now prompts for SW23. I verified that SW23 moved from branch #01 to #02 directly from a heuristic page, and that SW21 only changed the page. Vivado is building the updated hardware image.

## Assistant

The RTL regression passed, including held buttons, all six LCD pages, and one UART result per SW23 press. Vivado has finished synthesis and is preparing the design for placement.

## User

done

## Assistant

The new bitstream met the board’s 50 MHz timing constraint. I’m loading it onto the connected FPGA, then I’ll queue one branch so we can verify a physical SW23 press over UART.

## Assistant

**SW23 now advances one branch per press. SW21 cycles through the six LCD pages for that same branch.** This applies in manual replay mode with **SW5 and SW4 low**.

I loaded the updated bitstream onto your physical EDGE Artix-7 and verified that one SW23 press returned exactly one branch result over UART. I also tested SW21 page browsing on the updated virtual board.

Press **SW22** to leave the UART test and restart the built-in trace.

[Updated bitstream] · [Hardware UART log] · [Virtual board](htt[local path]

## User

for the real demo
I need a a terminal which shows the outputs of this branch predictor

next I need a 4 panel code comparison
the code in c before branch changes(only the function)
the code in asm before branch changes(only the function)

the code in c after branch changes(only the function)
the code in asm after branch changes(only the function)

I want 2 examples
I liked the sensor one, let's keep that, and I need another one

## Assistant

I’ll keep the sensor example and use the line counter from the paper as the second. I’ll prepare a live FPGA UART terminal and a four-panel view with the C and assembly functions side by side.

## User

done

## Assistant

The sensor run is complete on the physical FPGA and reproduced 18 → 0 direction misses. The line counter is running now. Its before-and-after comparison shows why fewer misses can still cost more cycles.

## Assistant

::browser-complete{title="Opened both four-panel comparisons"}

## Assistant

I left the **live UART terminal** open and ran both examples on your physical FPGA. Press **1** for the sensor, **2** for the line counter, or **3** to run both again. [Reopen the terminal] · [Full hardware UART log]

The [four-panel comparison](htt[local path] is open in the browser. Each example shows the function only, with **C on the left, RISC-V assembly on the right, before above, and after below**. The C panels express the behavior of the measured assembly. [Save the comparison as HTML]

| Example | FPGA direction misses | Rocket simulation cycles |
|---|---:|---:|
| **Sensor packet filter** — masking and unrolling remove two branches. Fault checks stay. | 18 → 0 | 169 → 128 on repeat calls |
| **Text line counter** — reversing the exit test adds 127 unconditional jumps. | 7 → 1 | 1,088 → 1,196 on the first call |

## User

can you sync the 4 panel code view with the live terminal so when I press SW23 on the real FPGA it highlights the branch in C and ASM and shows the prediction and actual result?

## Assistant

I’ll connect the code view to the physical UART replay. In manual mode, each SW23 press will highlight the branch that just ran and show its prediction and actual outcome.

## User

done

## Assistant

::browser-complete{title="Verified UART source highlighting"}

## User

it is off
okay

## Assistant

::browser-complete{title="Verified physical button synchronization"}

## Assistant

The [four-panel code view](htt[local path] now follows the live FPGA terminal. Each physical **SW23** press highlights the corresponding **C and assembly lines** and shows the prediction, actual outcome, and **HIT** or **MISS**.

I verified it on your board. Sensor event 21 highlighted the C loop and its `bnez` instruction. The FPGA predicted **not taken**, the branch was **taken**, and the browser showed **MISS**.

Keep **SW4 and SW5 low** for manual replay. The terminal is open, and the code view is ready for the next press. [Reopen the demo terminal]

## User

can you set pressing sw22 to reset the terminal, such it shows us [1] Sensor  [2] Line counter  [3] Both  [M] Mode (manual)  [Q] Quit > 1


explain me the demonstration pipeline

## Assistant

I’ll make SW22 interrupt the active replay, clear the live highlight, and return the terminal to its example menu. Then I’ll verify the reset on the physical board and walk through the demo from the source code to the FPGA result.

## Assistant

The simulation passed the reset test while waiting for SW23 and while a UART reply was in flight. In both cases the terminal returned to the menu, and the synced view cleared its highlight. Vivado is still building the hardware image.

## Assistant

Vivado has finished placement and is routing the design. In the demo, SW23 processes the queued trace entry, SW21 changes the LCD page for that entry, and SW22 ends the replay and returns you to the terminal menu.

## Assistant

**SW22 now cancels the current replay, clears the code highlight, and returns the terminal to the menu.** I verified this on the physical FPGA and confirmed the terminal could start another example afterward.

```text
[1] Sensor  [2] Line counter  [3] Both  [M] Mode (manual)  [Q] Quit >
```

### Demonstration pipeline

1. **Choose an example.** With **SW5 and SW4 low**, type `1` for the sensor or `2` for the line counter. Each runs the before and after versions. The terminal sends the recorded Rocket trace to the FPGA one control-flow event at a time.
2. **Process one branch.** When **D10** lights, press **SW23**. The FPGA uses the instruction address and branch history to make a prediction, compares it with the recorded outcome, and returns **HIT** or **MISS** over UART.
3. **Show what changed.** The terminal prints the result, and the [four-panel code view](htt[local path] highlights the matching C and assembly lines. **SW21** browses the LCD details for that same branch.
4. **Compare the versions.** The sensor went from **18 to 0 FPGA direction misses**. The line counter went from **7 to 1**, but its first run took **1,196 instead of 1,088 Rocket cycles** because the rewrite added 127 unconditional jumps. The FPGA reports prediction results, and Rocket simulation supplies the cycle counts.

Press **SW22** whenever you want to stop stepping and switch examples. [Updated bitstream] · [Hardware UART log]

## User

done

## Assistant

Confirmed. SW23 returned a branch prediction, then SW22 canceled the replay and brought back the menu. The terminal also successfully started the line-counter demo from that menu.

## User

can you bring up a heuristics menu on the webpage when sw21, diagrammatically show the changes in branch predictor state

## Assistant

I’ll use the visualization skill to build the predictor-state view. I’ll also make physical SW21 send its LCD page selection over UART so the browser opens the matching heuristic for the current branch.

## Assistant

::browser-complete{title="Verified browser predictor diagrams"}

## Assistant

The simulated SW21 signal opened the matching page in the browser without advancing the trace. The diagram showed a taken outcome entering the history (`00000000 → 10000000`) and training the selected BHT bit from `0` to `1`. Vivado is building the update for the physical board.

## User

done

## Assistant

::browser-complete{title="Verified live predictor state diagram"}

## Assistant

::browser-complete{title="Checked live heuristic selection"}

## Assistant

**SW21** now opens the [live predictor heuristics menu](htt[local path] and cycles through six pages in sync with the FPGA’s LCD. **SW23** advances to the next branch and updates the C and assembly highlights. **SW22** returns the terminal to its menu.

On the physical board, I verified all six SW21 pages. For the sensor loop branch, the FPGA predicted **not taken** and the actual outcome was **taken**. The diagram showed the history register shifting from `00000000` to `10000000` and the direction bit at BHT entry `00D` changing from `0` to `1`.

[Updated bitstream] · [Hardware UART log]

## User

use sw20 as a toggle between the after code and before code

## Assistant

I’ll wire physical SW20 into the live demo so it switches between the Before and After traces and updates the highlighted code on the webpage.

## Assistant

The page now marks which version is active. Pressing SW20 clears the old highlight and queues the first branch of the other version. The next SW23 press shows that version’s FPGA result. Vivado is building the update.

## Assistant

The simulated board switched Before → After → Before for both examples. The browser also cleared the previous result and highlighted the first branch in both After panels when its new result arrived.

## Assistant

::browser-complete{title="Refreshed live code comparison"}

## Assistant

The full simulation passed, including the existing SW21, SW22, and SW23 controls. I’ve refreshed the live page. Vivado is still finishing the bitstream for the board.

## Assistant

Vivado passed timing and generated the bitstream. I’m loading it onto the board and will queue the sensor example in Before mode for the live check.

## Assistant

::browser-complete{title="Verified live After replay"}

## Assistant

**SW20** now toggles the selected example between Before and After on the physical FPGA. Each press restarts the selected version at branch 1. Press **SW23** to step and highlight the matching C and assembly lines in the [live code view](htt[local path]

I verified Before → After on the board. The sensor’s After trace completed all 16 branches with zero direction misses. Both toggle directions passed simulation for the sensor and line counter.

[Updated bitstream] · [Hardware UART log]

## User

OKAY I NEED A PROPER DEMONSTRATION PIPELINE
WITH WHAT TO SAY AND WHERE

where does AI come into the loop, UART, why and how this is useful

## Assistant

I’ll check what the live demo actually runs, then give you a presenter script with what to show, which buttons to press, and what to say at each step.

## Assistant

**Start with one live branch miss.** Show why it happened, switch to the edited code, then use the line counter to show why you measure execution time as well as prediction misses.

Before presenting, open the [live four-panel code view](htt[local path] and the [FPGA terminal launcher]. Keep **SW5 and SW4 low** for manual Rocket replay. Have the [saved UART results for both examples] open so you can show the full totals after stepping through just a few branches.

:::writing{variant="document" id="81642" title="Five-minute FPGA demonstration script"}
### 0:00 · Open on the board and the four code panels

**Do.** Point to the Before and After C and assembly panels. In the terminal, enter `1` for Sensor.

**Say.** “A branch is a decision about which instruction to run next. The processor guesses while it waits for the answer. We’re going to watch one of those guesses on real hardware, change the code that caused it, and measure what the change buys us.”

### 0:35 · Show one branch going through UART

**Do.** Wait for **D10**, then press **SW23** three times, waiting for D10 between presses. Stop at `0x80000034`, where the terminal shows `P=N A=T MISS`. Point to the loop highlighted in C and `bnez` in assembly.

**Say.** “The laptop ran the program in the Rocket simulator and recorded each branch address and what actually happened. UART is the serial link between the laptop and the FPGA over USB. It sends one recorded branch to the board. The FPGA makes its prediction, then uses the recorded outcome to score and train it. The reply comes back over UART, and the laptop uses the branch address to highlight these two lines. Here, the board predicted that the loop would exit. It actually continued.”

### 1:25 · Show why that prediction missed

**Do.** Press **SW21 twice** to reach **History**. Point to the register diagram and BHT entry `00D`.

**Say.** “The predictor looked up entry `00D` using the branch address and its recent history. That entry predicted not taken. The branch was taken, so the board trained the entry from `0` to `1` and shifted the taken outcome into history. You can see `00000000` become `10000000`. That new history can select a different entry the next time this same instruction runs.”

### 2:00 · Switch to the edited sensor code

**Do.** Press **SW20**. Show **After code active**. Wait for D10 and press **SW23** once. Point to the mask and the retained `255` fault check in the After panels. Then show the saved totals.

**Say.** “Both versions sum the same 16 readings and return `1451` on this packet. The edit uses a mask to add either the reading or zero. It writes out the 16 steps, removing the loop-back branch. The fault checks stay. The FPGA saw **48 → 16 conditional branches** and **18 → 0 direction misses**. In the Rocket simulator, the immediate repeat improved from **169 to 128 cycles**. The first call went from **182 to 416 cycles**. For this input, the edit helped the repeat call and cost more on the first.”

### 3:00 · Show the line-counter trade-off

**Do.** Press **SW22**, enter `2` in the terminal, and step once with **SW23**. Press **SW20**, then step twice to show the edited conditional exit and the unconditional jump.

**Say.** “Both versions count two newlines in the same buffer. The edit flips the loop condition and uses an unconditional jump to return to the top. Direction misses drop from **7 to 1**, but the program executes **127 extra jumps**. Rocket takes **1,196 cycles instead of 1,088**. If we picked the version by miss count alone, we’d pick the slower one.”

### 4:00 · Show exactly where AI enters the loop

**Do.** Open the saved FFmpeg review and point to **Saved ChatGPT proposal**. Then show its measured row in the comparison.

**Say.** “AI enters after we measure the baseline. We give it the original assembly, the behavior it must preserve, and a report showing which branches missed and what the predictor saw. It proposes an edit. We compile it, check its answers, capture a fresh trace, and measure again. The two examples we just stepped through use prepared traces. This saved FFmpeg experiment shows the actual AI step. ChatGPT proposed processing three pixels at a time and handling the leftovers separately. It passed the checked inputs, and the measured Rocket loop went from **2,810 to 1,796 cycles**.”

**Close.** “The AI gives us a candidate to test. The FPGA shows what happened at each branch. Rocket tells us whether the program got faster. Together, those measurements let us decide whether the change is worth keeping.”
:::

[Saved AI proposal and review results] · [Exact evidence sent to the AI]

## User

okay so
first I need a run script, that when exec it will launch the runner terminal + the webpage
next, I use either sw23 or auto to move thru the branches

next I will get an output trace of the branches + the hurestics in a JSON file, I will open and show the JSON file

next, I will switch over the after/better branch trace, this
same use sw23 or auto to move thru the execution

## Assistant

I’ll make one launcher open both the terminal and the live webpage. I’ll also save a separate JSON trace for each Before and After run, with the branch results and predictor state recorded as you step or run automatically.

## User

the JSOn is what is fed into the AI, which makes the code better right, please show that as well

## Assistant

Yes. I’ll add an **Ask AI about Before** step that sends the captured JSON and the original function to Codex. The page will show the exact JSON sent and the proposal it returns. You can then use SW20 to replay the prepared After version on the board.

## Assistant

::browser-complete{title="Located the launched webpage"}

## Assistant

::browser-complete{title="Stopped desktop browser control"}

## User

done

## Assistant

The launcher opens the webpage, and the AI handoff worked with a saved hardware trace. Codex identified the two branch sites responsible for all 18 misses and proposed an edit. I’m checking the new JSON export against a fresh run on the board.

## Assistant

The physical run is complete. The Before JSON captured 48 branches and 18 direction misses. Codex proposed four-way unrolling from that exact JSON, and SW20 then produced a separate After JSON with 16 branches and zero direction misses.

## User

done

## Assistant

Run the [FPGA demo launcher]. It opens the runner terminal and the four-panel webpage.

1. **Run Before.** Keep **SW5 low** and choose `1` for Sensor or `2` for Line Counter. With **SW4 low**, press **SW23** whenever D10 lights. Flip **SW4 high** to run automatically.
2. **Show the evidence.** Open **Before trace JSON** on the webpage. It fills in live with each branch address, prediction, actual outcome, history change, BHT entry, and target information.
3. **Show the AI step.** Click **Ask AI about Before**. **JSON sent to Codex** opens the exact snapshot it received, including the original function. The proposal appears on the same page.
4. **Run After.** Press **SW20** to load the prepared, verified After trace. Step with SW23 or run automatically with SW4 high. Open **After trace JSON** to compare the results.

**Verified on the physical board:** the sensor went from **48 branches and 18 direction misses** to **16 branches and zero direction misses**. Codex read the Before JSON and proposed four-way unrolling. That proposal is a new candidate for correctness and timing tests. SW20 loads the prepared After version used for the measured comparison.

[Before JSON sent to Codex] · [Actual Codex proposal] · [After JSON]

Firefox desktop automation was unavailable, so I verified the capture and AI response through the local runner.

## User

can you now compile and test the code Codex actually proposed, generate a fresh branch trace, and make SW20 replay that on the FPGA so I can compare the real AI before and after?

also like give me a desktop folder with all that is required for a demo, also save the produced jsons in that folder

## Assistant

I’ll build and test the exact four-way-unrolled function Codex returned, then capture a fresh trace and wire it into SW20. I’ll also assemble a Desktop demo folder with the launcher, bitstream, source, and JSON evidence.

## Assistant

Both RV64I builds passed 8,449 correctness cases and returned 1,451 on the demo packet. The fresh traces show 32 → 20 conditional branches and 149 → 126 executed instructions. I’ll replay both traces on the FPGA to measure the direction misses.

## User

done

## Assistant

I compiled the exact four-way-unrolled C function Codex proposed, generated fresh RV64I traces for both versions, and verified that **SW20 replays the compiled Codex version on the physical FPGA**.

| Measurement | Before | Codex After |
|---|---:|---:|
| Correctness cases passed | 8,449 | 8,449 |
| Sensor packet sum | 1,451 | 1,451 |
| Executed RV64I instructions | 149 | 126 |
| Conditional branches | 32 | 20 |
| FPGA direction misses | 5 | 3 |
| Compiled function size | 64 bytes | 144 bytes |

The edit executed fewer instructions and grew the function. Rocket cycle timing remains unmeasured for this pair.

Everything is in the [RISC-V FPGA Demo Desktop folder]. Double-click [START DEMO.cmd], select **1** for Sensor, and use **SW23** to step or **SW4 high** to run automatically. Press **SW20** to switch versions. The folder includes the bitstream, source, executables, original AI proposal, and JSON files.

[Before FPGA JSON] · [After FPGA JSON]

## User

can you now measure the Rocket cycles for both builds on the first run and repeat run, and add the before/after timings to the demo webpage and JSONs?

## Assistant

I’ll look for the Rocket simulator used in the earlier measurements. Once I have a matching build running, I’ll measure both functions with the same packet and add the first-run and repeat-run cycles to the webpage and JSONs.

## User

okay see my plan is showing these demo examples, as a run we already have done and showing those outputs
like we have already done this AI loop and this is the best code we got out

so can you go back using the prev after code, since It seems better than this one

just show the json packages with the branch traces
that is all

## Assistant

I’ll pull the saved Before and earlier After JSONs from the completed FPGA run and verify that they match the version you want to present.

## Assistant

- [Sensor packet JSON] — uses the earlier masked, fully unrolled After code. FPGA direction misses went from **18 to 0**.
- [Line counter JSON] — FPGA direction misses went from **7 to 1**.

Both packages include the full recorded Before and After branch traces and the saved first-run and repeat-run Rocket timings.

## User

okay explain me what the LEDs above the switches are doing

## Assistant

I’ll check which LEDs the current FPGA design drives, including what changes when you step through a branch.

## Assistant

With **SW5 down** in the branch-predictor demo, **D10 is your cue to press SW23**. It lights when the FPGA has received the next branch and is ready to process it.

| LED | What it means when lit |
|---|---|
| **D10** | The next branch is ready. Press **SW23** in manual mode. |
| **D9** | The trace has finished. |
| **D8** | A laptop trace is loaded over UART. |
| **D6** | The branch result is being displayed. |
| **D5** | The predictor guessed the wrong direction. |
| **D4** | The branch was actually **taken**. |
| **D3** | The FPGA predicted **taken**. |

In manual mode, **SW23** processes the branch and starts on the Prediction page. Press **SW21 four times** to reach **Result**, where **D6** lights and you can read D3–D5. For the sensor loop’s first miss, **D3 is off**, **D4 is on**, and **D5 is on**. The FPGA guessed the loop would exit, but it continued. [Demo LED logic]

**D1** means the FPGA is configured, **D2** is power, and **D7** is Bluetooth status. [EDGE board manual](http[local path]

## User

i think they are not needed so remove them
just keep d5, 4, 3

I need one to highlight misses

## Assistant

I’ll turn off the other FPGA-controlled LEDs and make D5 light as soon as a branch prediction misses. I’ll also update the demo prompts so they no longer tell you to wait for D10.

## Assistant

The simulator confirmed that D5 lights on a miss while the LCD is still on the Prediction page. The terminal and webpage now say **Branch ready** in place of the D10 cue. Vivado is building the updated bitstream.

## Assistant

The full pin-level test passed. D5 turns on for a miss and clears on the next hit, and SW20–SW23 still work. I’ll load the bitstream onto the board once Vivado finishes.

## Assistant

Vivado has finished placement and is routing the design. The Desktop demo is ready to switch to the new bitstream and the on-screen **Branch ready** cue.

## Assistant

The bitstream passed timing and design checks. I’m loading it onto the board now.

## User

yes

## Assistant

The board is updated. The demo now uses only three LEDs.

- **D5** lights immediately on a direction miss and clears on the next hit.
- **D4** lights when the branch was actually taken.
- **D3** lights when the FPGA predicted taken.

We verified D5 on the physical board. For manual stepping, press **SW23** when the terminal or webpage says **Branch ready**. [Start the updated demo]

## User

explain me what the does the 7 segment display show
next explain all the heuristics with sw21
remove any if deemed not needed for demo

## Assistant

The **seven-segment display shows the running count of direction misses** for the current replay. It starts at `00`. Each completed branch whose predicted direction differs from its actual direction adds one. **D5 shows the latest miss** and the **seven-segment display shows the total**. Switching versions with **SW20** starts a fresh count.

With **SW4 low**, press **SW23** to process a branch. The LCD starts on **Prediction**. Each **SW21** press moves to the next page for that same branch.

| SW21 presses | Page | What to point out |
|---:|---|---|
| 0 | **Prediction** | Did the FPGA guess **taken** or **not taken**? |
| 1 | **Sources** | A conditional branch gets its direction from the **Branch History Table (BHT)**. A jump is taken by definition. This page also shows where a target guess came from, if available. |
| 2 | **History** | The recent branch outcomes and the table entry selected for this lookup. The webpage diagrams how the actual outcome shifts into the history after the branch resolves. |
| 3 | **Last trainer** | Which previous branch last updated that table entry. Different branches can share an entry, so the last trainer can have a different address. |
| 4 | **Result** | The predicted and actual directions side by side, with **HIT** or **MISS**. |
| 5 | **Target** | For a taken branch, whether the FPGA guessed the right destination, guessed the wrong one, or had no target guess. |

I’d keep all six pages available and show **Prediction → History → Result** in the main demo. **Sources**, **Last trainer**, and **Target** answer useful follow-up questions. For a quick live example, stop on a miss, show the history diagram, then point to **D5** and the incremented miss count.

## User

I feel like some of these can't be explained with the time we have to show and also learn
so please dumb it down a little

## Assistant

For the demo, show just **Result** and the **miss counter**. That tells the whole story in about 20 seconds.

1. **Press SW23** to step one branch. Say, “The FPGA guesses whether the program will jump or keep going.”
2. **Press SW21 four times** to reach **Result**, or click **Result** on the webpage. Say, “Here’s what it guessed, and here’s what actually happened.”
3. **Point to D5 and the seven-segment display.** Say, “D5 lights when the guess is wrong. The number counts how many wrong guesses we’ve had in this run.”

Then press **SW20** to switch versions and compare the totals. For the saved sensor example, that’s **18 misses Before and 0 After**.

Skip the other SW21 pages in the timed demo. If someone asks how the FPGA learns, open **History** and say, “The board remembers recent outcomes and uses them to help make its next guess.”

## User

can you make SW21 go straight to Result on the first press, then History on the next press? keep Prediction as the default and remove the other pages for the demo

## Assistant

I’ll make SW21 cycle through Prediction → Result → History, and match the webpage to that order.

## User

first push this whole convo and work back the same repository with entire-cli and gh

## Assistant

I’ll check the repository and Entire CLI first, then publish the conversation and work to the existing GitHub repository. I’ll keep the in-progress SW21 build status explicit.
