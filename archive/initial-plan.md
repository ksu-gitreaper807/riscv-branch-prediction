# Branch Predictor on FPGA: Project Context

*A summary of the planning discussion so far, for teammates. It covers the project goal, the background concepts, the options we looked at, and the direction currently being considered.*

---

## 1. What the project is

**Goal:** Build a **branch predictor** on an **FPGA**, in the context of a **RISC-V** processor (e.g. Rocket), and **physically show what happens when a CPU predicts a branch** when it meets a condition (`if`, loop, etc.).

**Current status:** Still in the planning phase. No code or hardware yet. We are choosing an approach. The current direction (from a teammate) is **Option A, trace-driven, as a micro-optimization platform** (Section 5).

**Open questions we still need to answer (see Section 9):** which FPGA board, team size and timeline, who knows Verilog/Chisel, how the trace gets to the board, and which programs we want to optimise.

---

## 2. Background concepts (from the ground up)

### 2.1 The CPU pipeline
A CPU works like an assembly line. Each instruction goes through stages, and several instructions are in flight at once:

1. **Fetch:** read the next instruction from memory
2. **Decode:** work out what it means
3. **Execute:** do the math or comparison
4. **Memory:** read or write data memory
5. **Writeback:** store the result in a register

### 2.2 Why branches are a problem
A **branch** is an `if`, a loop condition, or anything that chooses between two paths. The CPU only learns the answer in Execute, but Fetch and Decode have already started on the *next* instructions. The CPU can:
- **Stall** (wait): wastes cycles on every branch (about 1 in 5 instructions is a branch), or
- **Guess:** this is **branch prediction**.

- **Right guess:** no cost.
- **Wrong guess (misprediction):** the wrong-path instructions are thrown away (a **flush**), and the CPU restarts. This costs several cycles, the **misprediction penalty** (roughly 3 to 20 cycles depending on the design).

A better predictor means fewer flushes and a faster CPU.

### 2.3 What has to be predicted
1. **Direction:** taken (jump) or not taken (fall through)?
2. **Target:** where does it jump to? Handled by the **BTB (Branch Target Buffer)**, a table saying "the branch at address X last jumped to Y."

---

## 3. Predictor types (simple to smart)

**Static (fixed rule, no memory)**
- *Always not-taken* / *always taken*
- *BTFN (backward taken, forward not taken):* backward jumps are usually loops, which are usually taken. Forward ones are usually `if`s, guessed not taken.

**Dynamic (learns from history)**
- **1-bit predictor:** remembers only "last time, was it taken?" A loop gets two mispredictions per run (exit and re-entry).
- **2-bit saturating counter (bimodal):** four states: *strongly not-taken, weakly not-taken, weakly taken, strongly taken*. It takes two wrong outcomes in a row to flip the prediction. This is the classic baseline.
  - **PHT (Pattern History Table):** the table of these counters.
- **Correlating / two-level predictors:** many branches depend on other recent branches. A **GHR (Global History Register)** is a shift register of the last N outcomes.
  - **gshare:** XOR the history with the branch address to pick a counter
  - **gselect:** concatenate history and address bits instead
- **Tournament:** runs two predictors (e.g. bimodal and gshare) and a "chooser" learns which to trust per branch
- **Perceptron:** a tiny neural network, with learned weights per history bit. It handles long histories well and suits FPGA DSP blocks
- **TAGE:** state of the art. Several tables with different history lengths, and the longest matching one wins
- **RAS (Return Address Stack):** special predictor for function returns (push on call, pop on return)

---

## 4. Hardware, tools and terms

| Term | Meaning |
|---|---|
| **FPGA** | A chip of reconfigurable logic: **LUTs** (small logic functions), **BRAM** (memory blocks), **DSP** (multiplier/adder blocks). You describe a circuit and it becomes that circuit. Cheap boards: Basys3, Arty A7 (Xilinx/AMD), DE10-Nano (Intel) |
| **RISC-V** | An open, free instruction set. **RV32I** = 32-bit base integer instructions (simplest variant) |
| **Verilog / SystemVerilog / VHDL** | Traditional hardware description languages |
| **Chisel** | Hardware language embedded in Scala that generates Verilog; used by Rocket and BOOM |
| **Rocket (Rocket Chip)** | Berkeley's real **in-order** RISC-V core, generated from Chisel. Already has a small predictor (BTB + gshare-style BHT + RAS) in `rocket/BTB.scala` |
| **BOOM** | Berkeley's **out-of-order** RISC-V core. Pluggable predictors (bimodal, gshare, TAGE, loop). Much bigger on an FPGA |
| **Chipyard** | Framework bundling Rocket, BOOM, peripherals and build/simulate/FPGA scripts |
| **Other cores** | VexRiscv, Ibex, PicoRV32 (small, simple), CVA6 (Linux-capable) |
| **Spike** | The official RISC-V software simulator; can log every instruction |
| **QEMU** | Another emulator |
| **Verilator** | Compiles hardware designs into fast software simulation |
| **Branch trace** | A log of every branch executed: address, taken or not, target |
| **FireSim** | Runs large designs (BOOM) on cloud FPGAs at near-real speed |
| **Vivado ILA** | Built-in logic analyzer that records internal FPGA signals live |
| **UART** | Simple serial link to a PC (slow) |

### Metrics
- **Accuracy:** percentage of branches predicted correctly
- **MPKI:** mispredictions per 1000 instructions (fairer than accuracy)
- **IPC:** instructions per cycle (overall speed)
- **Area cost:** LUTs and BRAM used
- **Timing:** a complex predictor can lower the maximum clock

---

## 5. The four options

| # | Approach | Effort | Hardware | What it shows |
|---|---|---|---|---|
| **A** | **Trace-driven predictor on the FPGA.** Run programs on Spike/QEMU, record the branch trace, stream it into an FPGA predictor, read back hits and misses | Low | Any cheap board | Predictor internals clearly, but no real pipeline (no visible flush or penalty) |
| **B** | **Own RV32I 5-stage pipeline with a pluggable predictor** (Verilog/SV, or start from VexRiscv/Ibex) | Medium | Cheap board | Whole story: fetch, predict, resolve, flush, penalty cycles |
| **C** | **Rocket in Chipyard with a modified BHT/BTB** | High | Arty100T, Nexys Video, VCU118 | A real core running real software (CoreMark, Linux). Steep tooling learning curve |
| **D** | **BOOM in Chipyard/FireSim**, comparing predictors | Highest | VCU118 or cloud FPGAs | Research-grade results (MPKI, IPC across benchmarks) |

**Initial recommendation (before the trace idea):** Option B is the best fit for *visually showing* what happens during prediction, with Option A as a quick warm-up. C and D only if "runs on real Rocket/BOOM" is required.

---

## 6. Ideas for making it "physical" (visualisation)
- **Single-step / slow-clock mode:** a button advances one cycle, LEDs show fetch PC, predicted vs actual direction, flush signal
- **Live counter state:** LEDs showing the 2-bit counter state of a few PHT entries, so people watch a loop branch "train"
- **HDMI/VGA output:** heatmap of the PHT, scrolling GHR bit stream, running accuracy graph
- **7-segment display:** hit/miss counters, MPKI
- **Host dashboard over UART:** Python/web page animating events
- **Vivado ILA:** waveforms of real mispredictions for the report

---

## 7. Our current direction: Option A as a micro-optimization platform

**Teammate's idea:** use Option A so that when a program runs, its **branch trace** is produced and fed into the FPGA. Using that trace stream, we **iterate to eliminate or minimise branch misses** by studying the trace and changing things.

### 7.1 The loop
```
 your program ──► run on Spike/QEMU ──► branch trace ──► FPGA predictor
      ▲                                                       │
      │                                                       ▼
 change the code  ◄──── report: which branches miss, why ◄── per-branch stats
```
1. Run the program in a simulator that logs every branch.
2. Stream the trace to the FPGA.
3. The FPGA runs the predictor and keeps per-branch counters.
4. Read back a report such as "branch at `0x1040`: 1M executions, 480K misses."
5. Map the address to a **source line** (compile with `-g`, use `addr2line`/`objdump`).
6. Fix the code, re-run, and compare miss counts.

It is effectively a **profiler for branch behaviour** (like `perf`) with a controllable predictor model.

### 7.2 What "optimizing" can mean (the team needs to pick)
1. **Optimise the program** so branches become predictable or disappear. This is the strongest reading:
   - branchless code (conditional moves, arithmetic masks)
   - sorting or partitioning data (a loop over sorted data is much faster than over random data)
   - loop unrolling, reordering `if` chains, `__builtin_expect`, profile-guided layout
2. **Optimise the predictor** (table size, history length, algorithm) for a given program, i.e. a design-space exploration tool
3. **Both**

Suggested framing: (1) is the headline, (2) is a supporting feature.

### 7.3 Strengths
- Produces actionable output: "this branch misses 48%" is something a programmer can fix
- The predictor is swappable and observable. Branches that stay hard for *every* predictor are inherently unpredictable, which is where code changes help most
- The FPGA can consume a trace at one branch per cycle, so billions of branches can be replayed

### 7.4 Honest challenges
1. **Why an FPGA at all?** A software simulator could do this. We need a good answer: real hardware cost (LUT/BRAM/clock), fast replay, runtime-reconfigurable predictors (switches), and live physical visualisation. We should also keep a **software reference model** and check that the FPGA matches it exactly (this doubles as verification).
2. **Our model is not the real CPU's predictor.** Intel/ARM use proprietary designs. Tuning to the quirks of our model may not transfer, though removing a truly random branch helps almost everywhere. We should validate on a real machine (`perf stat -e branch-misses`).
3. **Trace size and transport.** Real traces are huge. Options: compress (store only the taken bit, and targets only on change), sample hot regions, and use a fast link (Ethernet, USB/FTDI, PCIe) or preload the trace into the board's DDR. UART is too slow beyond toy programs.
4. **Mapping misses back to code.** The FPGA only sees addresses, so we need tooling joining stats with `objdump` and debug info. Without it the platform just produces numbers.
5. **Trace-driven has no wrong-path effects.** A trace contains only committed instructions, so there is no wrong-path fetch or cache pollution. We report MPKI and misses, and *estimate* cost as `misses × penalty`.
6. **Indirect branches and returns** (`switch`, virtual calls) need target prediction. Suggestion: version 1 handles **conditional branches only**.

### 7.5 Suggested architecture

| Layer | Job |
|---|---|
| Trace generator (PC) | Spike commit log, QEMU, `perf` or Intel PT |
| Trace formatter (PC) | Compress and pack the records |
| Transport | UART for the first prototype, then something faster |
| FPGA predictor core | Predictor plus per-branch hit/miss counters plus global stats |
| Stats readback | Counters read over the same link (or the FPGA streams a per-branch miss stream back so the PC aggregates; simpler and more accurate than a hashed BRAM table) |
| Analysis tool (PC) | Join with `objdump`/`addr2line`, rank hot mispredicting branches, show source lines |
| Front-end | Terminal table first, maybe a web dashboard later |

### 7.6 Ideas to make it stand out
- **"Branch lint":** classify each hot mispredicting branch ("data-dependent random, consider branchless", "short-trip-count loop", "correlated with another branch")
- **Before/after diff** of branch-miss reports between two versions of a program
- **Suggestion engine** for common idioms
- **Predictor sweeps:** curves of misses vs table size for the user's own program

### 7.7 Suggested build order
1. **Software reference predictor and trace pipeline** (no FPGA yet), giving early results and golden outputs
2. **FPGA bimodal and gshare predictors**, verified against the software model
3. **Analysis tool** mapping misses to source lines (this is what makes it a platform and not just an evaluator)
4. **Two or three demo programs** with known branch problems (sorted vs unsorted array, binary search, state machine) and a full before/after story

---

## 8. Other directions mentioned (if we want something novel)
1. **Security:** a Spectre-style demo on our own core (show predictor state leaking, then add and cost a mitigation like flush/partition)
2. **Perceptron predictor on FPGA** (DSP blocks suit it, and few student projects try it)
3. **Runtime-switchable predictors** via board switches, compared live on the same workload
4. **Power/energy** per predictor (is a miss or a big table costlier?)
5. **Compiler interaction:** how `__builtin_expect`, unrolling or branchless code changes predictor behaviour

---

## 9. Open questions (needed to produce a concrete plan)
- **Which FPGA board do we have?** (decides what is realistic)
- **How is the trace fed to the board?** (UART, USB, Ethernet, preloaded in DDR)
- **Time available and team size?**
- **Who knows Verilog, Chisel, or neither?**
- **Which programs will we optimise?** (small benchmarks we write, or existing code)
- **What does "optimize" mean to us?** (program, predictor, or both; see 7.2)
- **Conditional branches only for v1?** (recommended)

*Next step once these are answered: draft the trace format, the module breakdown and a milestone plan, then set up the project skeleton.*

---

*A note on terminology: the first message in the chat said "Rocket V". This almost certainly means **Rocket Chip** (the Berkeley RISC-V core in Chipyard).*
