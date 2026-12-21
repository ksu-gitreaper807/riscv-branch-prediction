Pipelining a real FFmpeg filter: black-frame detection
====================================================

FFmpeg 9.1's vf_blackframe.c calls blackframe_slice() for each horizontal
slice. It reads the visible luma pixels row by row, counts samples strictly
below the threshold, then adds the slice's count to a frame total. FFmpeg
reports the integer percentage and uses the amount option to classify frames.
The default threshold is 32 and default amount is 98 percent.
Upstream: https://github.com/FFmpeg/FFmpeg/blob/n9.1/libavfilter/vf_blackframe.c

1. Run the video application (FFmpeg, FFprobe, GHDL, Python 3)
--------------------------------------------------------------
From the extracted folder:
    python video_demo.py my-video.mp4
    python video_demo.py my-video.mp4 --fade --output fade-results.json

Use an 8-bit YUV video, e.g. a phone recording. To make a demo input:
    ffmpeg -f lavfi -i testsrc2=size=320x180:rate=30:duration=4 -c:v libx264 -pix_fmt yuv420p demo.mp4
    python video_demo.py demo.mp4 --fade

The script selects source frames 0, 30, 60, 90 if present. The optional
controlled fade acts on those selected frames. FFmpeg decodes the video,
extracts luma, runs its own blackframe filter, and delivers the very same
gray8 bytes to the VHDL simulation. Python independently counts pixels.
The test requires identical exact pixel counts for VHDL and Python and
identical integer percentages for VHDL and FFmpeg. A 0% result can include
some dark pixels because FFmpeg truncates to whole percent. For an unmodified
full video, run FFmpeg itself:
    ffmpeg -i my-video.mp4 -vf blackframe=amount=98:threshold=32 -an -f null -

2. Explain the hardware pipeline
--------------------------------
On a valid rising edge, stage 1 captures the pixel, threshold and end-of-frame
flag. At the next rising edge, stage 2 compares that pixel with its threshold.
At the following edge, stage 3 includes it in the count and, for the final
pixel, emits the frame total. While stage 3 counts pixel A, stage 2 classifies
B and stage 1 accepts C. Under continuous valid input, throughput is one pixel
per clock; each result emerges two rising-edge intervals after capture. Frame
padding stays on the host. The testbench checks gaps, back-to-back frames,
the final pixel, and the output cycle. This is a separate, synthesizable RTL
core tested with GHDL. It has no board-level video receiver or bitstream.
The host computes the percentages and applies the 98% rule.

3. Explain the CPU pipeline (Chipyard Rocket)
---------------------------------------------
row.S contains three RV64I schedules implementing the same pixel operation.
    scalar:         load, compare, accumulate, repeat for each byte
    four_serial:    do that four times before the loop branch
    four_scheduled: issue four loads, then four comparisons, then four adds

Grouping the loads gives an in-order CPU useful independent instructions
while each load result becomes available. The two four-wide schedules have
the same dynamic instruction count, branch PC, and outcome sequence. This
experiment compares hand-written row loops for the FFmpeg operation. The
FFmpeg binary on the host still uses its own compiled, slice-threaded filter.

results/row-summary.json contains first and immediate-repeat Rocket cycle
intervals, retired instructions, branch executions, and software replay
misses for the existing EDGE 64-entry bimodal predictor. Timing covers the
first loop instruction retiring through the first instruction after the
loop retiring. Each variant checks its result after both calls. The row
fixture luma-row.bin is the 368 visible bytes at y=184 in the controlled
fade's source frame 60. 35 bytes are below 32. Source rows in the original
FFmpeg function can have any width or stride; this four-wide benchmark
requires an extracted row whose length is divisible by four.

To rebuild the measurements on the desktop:
    python rocket_rows.py ~/Desktop/chipyard luma-row.bin results

4. Use the existing EDGE bitstream
----------------------------------
The current bitstream can replay the Rocket branch traces. With SW4 high,
the 92-event traces take about 46 seconds each. From the extracted folder:
    python -m serial.tools.list_ports -v
    python host/replay.py /dev/ttyUSB1 results/four_serial.json serial-report.json
    python host/replay.py /dev/ttyUSB1 results/four_scheduled.json scheduled-report.json

Replace the port with your board's UART channel. Each should give 2 misses.
Point to the measured Rocket cycles to show why instruction scheduling changes
speed even with identical branch predictions. The board computes branch
predictions; the streaming pixel pipeline runs in the separate VHDL test.

Results shipped here were produced with native FFmpeg 9.1 on the desktop,
Chipyard RocketConfig, and GHDL. The original complete video stays local.

AI-guided source optimization
-----------------------------
See ai_loop/README.md for the measured edit-and-replay loop. This experiment
uses the RocketConfig LCD predictor and its UART protocol. It validates edited
row kernels on Rocket before ranking their direction misses and CPU cycles.
