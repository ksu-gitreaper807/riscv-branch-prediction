# AI-guided FFmpeg blackframe experiment

The workload is the FFmpeg demo’s RV64I implementation of the blackframe luma-row count. The input is a 368-pixel row extracted from a video. Each candidate must return exactly the number of unsigned luma samples below 32. The installed FFmpeg filter provides an independent integer percentage for each fixture.

ChatGPT writes a **replacement RV64I assembly loop**. The prompt is built from the best version’s JSON report, with its source, scores, counts by branch PC, and representative misses including the history, table slot, prediction and actual outcome. ChatGPT returns a JSON object with an `assembly` string and a `reason`. The runner inserts that body between the original measurement labels. It keeps startup, fixtures, and output checks in the harness. The prompt lists the supported instructions, registers and local-label syntax. Directives, stores and calls are outside this row-counting kernel’s interface.

For each version the runner compiles the edited source and executes it twice on the Chipyard Rocket CPU simulator for each of four fixtures. Those include the measured row, one dark pixel, nine bright pixels, and a 25-pixel row containing 31, 32 and 33. A wrong answer disqualifies the version before predictor replay. For the measured row, the runner extracts a fresh trace from the retired instructions, including the direct jumps introduced by the exit edit. It replays that trace from a cold predictor through the existing board protocol. Ranking minimizes conditional direction misses, then measured Rocket loop cycles. The comparison covers the traced row loop. Startup, output checks and surrounding FFmpeg work are outside that interval.

## Run on the desktop

Use Python 3, FFmpeg, the desktop Chipyard Rocket setup. Interactive mode works with an ordinary ChatGPT conversation and requires no API key. To run the board RTL simulation, add GHDL, a C++ compiler and Verilator 5 to PATH. Start in the extracted `ffmpeg-blackframe/ai_loop` directory. Use a fresh output directory for each search.

```sh
export PATH="$HOME/Desktop/chipyard/.conda-env/bin:$PATH"
bash build-sim.sh "$PWD/build"
python3 optimize.py --chipyard "$HOME/Desktop/chipyard" \
  --sim "$PWD/build/obj/Vedge_rocket" --rounds 5 --out my-run
```

After the baseline completes, open the printed `proposal-N/chatgpt-prompt.txt` and paste or attach it in ChatGPT. Paste its one-line JSON answer at the prompt or save the response as plain JSON and enter `@/path/to/reply.json`. Newlines in the assembly string use JSON’s normal `\n` escaping. The runner validates the body, compiles and tests it, and replays each passing version. An incorrect result excludes the edit from ranking. The next proposal gets the incumbent’s measurements and earlier trial scores or errors.

For an unattended run with an OpenAI model, set `OPENAI_API_KEY` in your shell and add `--proposer openai` to the same command. This sends the measured source excerpt and a summary with sampled misses to the OpenAI Responses API. Use `--openai-model MODEL` to select an API model available to your account (default `gpt-4.1`). Each proposal saves the request payload and validated decision. [OpenAI API quickstart](https://developers.openai.com/api/docs/quickstart)

With the matching Rocket LCD image programmed, connect USB, set SW4 **high** for automatic replay and use `--port /dev/ttyUSB1` in place of `--sim ...`. Use the Python environment containing pyserial for this mode. The FPGA runs the predictor replay. The desktop still executes the edited kernel on the simulated CPU. To reproduce the original offline experiment, pass `--proposer learner`. Its six-version results are in `measured/`. For Ollama, run `ollama pull qwen2.5:0.5b` with Ollama running and add `--model qwen2.5:0.5b` to the search. Set `--ollama` for a different service URL. Only the proposal request goes to that service.

## Read the result

Open `summary.json` first. The `best` field names the winning directory. Each accepted version contains its edited `row.S`, its measured `trace.json`, and its board `report.json`. The latter includes individual prediction failures. Each `proposal-N` directory records the prompt or API request and the proposed source and rationale. In ChatGPT and OpenAI modes each round tries a new source proposal. The winner is the best measured version so far, including the baseline. The older learner and Ollama modes keep their six-choice search. The result applies to these edits, fixtures, and cold replay conditions. It does not establish a whole-video speedup or equivalence for every possible input.

The verified free-form example is in `freeform-measured/`. ChatGPT supplied a three-pixel loop with runtime tail handling. Its cold replay had 2 direction misses and the Rocket loop took 1,796 cycles, compared with 7 and 2,810 for the baseline. All four correctness fixtures passed.

## Human or external-agent review

Use `--proposer reviewer --rounds 1` with the same simulator or board options above. The baseline runs first. Open the printed `proposal-1/review-packet.txt` and submit a JSON object with `author`, `reason` and `assembly`, or type `@/absolute/path/to/proposal.json`. An external agent can prepare the same file. To compare independent proposals, start a fresh one-round run for each using the same input and backend. To refine the winning edit interactively, use multiple rounds instead.

The submitter supplies the author label. The packet includes source, branch counts and sampled misses, prior scores, and compact trace rows (all through 1,024 events, otherwise the first and last 512). Compare the accepted submission in `proposal-1/decision.json` with the proposed change in `rewrite-1/review.diff`. Correctness failures appear in `rewrite-1/rejected.json`. Passing candidates have per-event reports. The ranking in `summary.json` is a measurement, independent of a reviewer's decision to adopt the change.

The `review-demo` folder contains replayable AI, alternative and deliberately incorrect submissions. For a blind comparison, have the reviewer write their expected edit and acceptance criteria before opening the AI reply. Useful criteria include the exact threshold, valid memory accesses for every supported width, remaining loop branches and acceptable code complexity. Record their verdict alongside the measured result. Fixture agreement is evidence, not a general proof of memory bounds or equivalence.
