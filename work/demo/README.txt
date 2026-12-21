Rocket branch-prediction dry run

Both versions count odd integers from 8 down to 1 and signal failure if the
result differs from 4. The named loop region excludes boot and result checking.
The loop-cycle interval starts at the first retirement of region_begin and ends
at retirement of the first instruction after the loop. These are Rocket RTL
trace timestamps. Simulator wall time includes startup and shutdown.

The independent proposed FPGA predictor has 64 two-bit counters indexed by
(PC >> 2) % 64. Each run begins with all entries weakly not taken (state 1).
Predict taken at state 2 or 3, then update using the observed branch direction.
The JSON records each prediction. Rocket's native predictor miss count was
not instrumented. The trace and the cycle measurements come from Rocket.

To reproduce, extract the archive into a writable directory, change into it
and run the following commands with the existing Desktop Chipyard installation.
These commands overwrite the extracted run products.
  python3 run.py ~/Desktop/chipyard
  python3 replay.py ~/Desktop/chipyard
