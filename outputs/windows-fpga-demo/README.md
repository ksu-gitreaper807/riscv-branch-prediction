# EDGE Windows demo

Follow the [master handoff](../../handoff/instructions.md) for setup, presentation notes, expected results and troubleshooting. Extract the full repository. The runner imports the [board replay code](../edge-combined/replay.py) from the neighboring directory.

Use **PROGRAM FPGA.cmd** with [edge_combined_three_pages.bit](FPGA/edge_combined_three_pages.bit), then **START DEMO.cmd**. The [catalog](data/catalog.json) selects the earlier, fully unrolled sensor comparison. The files under `Code/` document a separate compiled experiment.

For an offline walkthrough, open **FPGA Controls.html** or inspect the [sensor](fpga-traces/Sensor%20packet.json) and [line counter](fpga-traces/Line%20counter.json) results.
