# RISC-V branch prediction

**[Start here — EDGE setup and demonstration](handoff/instructions.md)** · [Latest three-page bitstream](outputs/windows-fpga-demo/FPGA/edge_combined_three_pages.bit) · [Windows runner](outputs/windows-fpga-demo/)

**How much can a branch trace tell us about the cost of changing code?** We followed predictions through the history table, measured execution separately, and used input fuzzing to study how data changes the outcome.

**[Poster and report handoff](poster/README.md) · [Current four-page paper](outputs/RISC-V-Branch-Prediction-Study.pdf) · [LaTeX source](outputs/RISC-V-Branch-Prediction-Study.tex) · [Download everything](https://github.com/ksu-gitreaper807/riscv-branch-prediction/archive/refs/heads/main.zip)**

Kushal Gowda S, N Litheesh, Mayaskara Bhat and K. B. Ramesh  
Department of Computer Science, RV College of Engineering, Bengaluru

![Rocket results comparing direction misses with first-run cycles](poster/rocket.png)

The inverted loop avoided six direction misses but executed 127 additional jumps. Grouping four bytes per iteration eliminated 96 pointer updates and 96 branches. On this sample the grouped version used **36.9% fewer first-run cycles** than the original.

## Development history

[Read the Codex conversation](CONVERSATION.md) from December 1 to 23, 2026. The matching Entire checkpoint contains the same public messages. Use this history for design decisions and debugging context. The current paper supersedes early estimates.

## Explore without hardware

Download the ZIP, extract it and open [the interactive branch graph](outputs/rocket-state-graph.html) in a browser. The built-in example illustrates predictor state. Use the [line-counter events](outputs/line-count/original.json) for the paper's measurements. See the [animation](outputs/rocket-state-graph-preview.gif) for a preview.

From the repository root, run the following with Python 3 to check the reported measurements and regenerate the CSV files.

    python3 poster/check.py
    python3 poster/charts.py

## Find the evidence

| Question | Files |
|---|---|
| What did Rocket execute? | [Assembly, input and three replay reports](outputs/line-count/) |
| How did the input affect prediction? | [VexRiscv line-counting experiment](outputs/line-count/fuzzer/) |
| What ran on the board? | [Sensor UART log](outputs/sensor-demo/board-run-0d89Yu/console.log), [Rocket replay RTL and LCD instructions](outputs/edge-rocket-lcd/handoff.md), [routed Vivado reports](outputs/edge-rocket-lcd-vivado-reports/) |
| How do the two modes share a board? | [SW5 dual-mode design and tests](outputs/edge-combined/README.md). Its bundled firmware uses brightness inputs. |
| How can a human or AI review a proposed change? | [Archived comparison with a deliberately wrong candidate](outputs/ffmpeg-blackframe/ai_loop/review-demo/REVIEW.md) |
| How do I reproduce the experiments? | [Build notes and file map](docs/reproduce.md) |

The current PDF is an author manuscript. The earlier [planning notes and drafts](archive/) document the project's evolution. The current paper and measured data take precedence. Public copies omit personal contact information, student IDs and device identifiers. Source, data and reports are unpacked here in place of redundant ZIPs. Local tool installations, private sessions and temporary build products are excluded.

Third-party components retain their own notices, including [Rocket](outputs/edge-rocket-lcd/rocket/) and [VexRiscv](outputs/line-count/fuzzer/LICENSE.VexRiscv).
