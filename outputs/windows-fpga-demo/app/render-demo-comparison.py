from html import escape
from pathlib import Path
import re
import sys
from demo_catalog import load_catalog
from demo_functions import FUNCTIONS
from demo_sites import BRANCH_SITES

sensor_metrics = None
if "--catalog" in sys.argv:
    _, sensor_metrics = load_catalog(sys.argv[sys.argv.index("--catalog") + 1])
sensor_before_c, sensor_before_asm = FUNCTIONS["sensor", "before"]
sensor_after_c, sensor_after_asm = FUNCTIONS["sensor", "after"]
line_before_c, line_before_asm = FUNCTIONS["line", "before"]
line_after_c, line_after_asm = FUNCTIONS["line", "after"]

c_words = {"int", "unsigned", "char", "const", "for", "if", "return", "do", "while"}
asm_words = {"mv", "li", "lbu", "beq", "bltu", "add", "addi", "bnez", "ret", "srli", "neg", "and", "xori", "seqz", "bne", "j"}
tokens = re.compile(r"'(?:\\.|[^'])+'|\.[A-Za-z_]\w*|\b[a-zA-Z_]\w*\b|\b\d+u?\b")

def decorate(line, language):
    parts = []
    end = 0
    for match in tokens.finditer(line):
        parts.append(escape(line[end:match.start()]))
        value = match.group()
        words = c_words if language == "C" else asm_words
        css = "op" if value in words else "literal" if value[0].isdigit() or value[0] == "'" else "symbol" if value.startswith(".") else ""
        parts.append(f'<span class="{css}">{escape(value)}</span>' if css else escape(value))
        end = match.end()
    parts.append(escape(line[end:]))
    return "".join(parts)

def panel(phase, language, code, changed):
    family = "language-c" if language == "C" else "language-asm"
    label = "Equivalent C" if language == "C" else "RISC-V assembly"
    example = "sensor" if "sum_sensor_packet" in code else "line"
    markers = {
        site: c if language == "C" else asm
        for site, c, asm, _ in BRANCH_SITES[(example, phase.lower())].values()
    }
    lines = code.splitlines()
    def matches(marker, number, line):
        return marker == number if isinstance(marker, int) else marker in line
    for marker in markers.values():
        if sum(matches(marker, number, line) for number, line in enumerate(lines, 1)) != 1:
            raise ValueError(f"Expected one {language} line for {example} {phase}: {marker}")
    rows = []
    for number, line in enumerate(lines, 1):
        site = " ".join(key for key, marker in markers.items() if matches(marker, number, line))
        site_attr = f' data-site="{site}"' if site else ""
        css = "code-line change" if any(key in line for key in changed) else "code-line"
        rows.append(f'<span class="{css}"{site_attr}>{decorate(line, language) or " "}</span>')
    return f'<article class="panel {phase.lower()}"><h3><span>{phase}</span>{label}</h3><pre tabindex="0"><code class="{family}">' + "\n".join(rows) + "</code></pre></article>"

def section(key, title, desc, takeaway, metrics, panels, evidence=""):
    hidden = "" if key == "sensor" else " hidden"
    metrics = "".join(f"<div><dt>{caption}</dt><dd>{value}</dd></div>" for caption, value in metrics)
    return f"""<section class="example" id="{key}" role="tabpanel" aria-labelledby="tab-{key}"{hidden}>
       <div class="example-head"><div><h2>{title}</h2><p>{desc}</p></div><dl>{metrics}</dl></div>
       <p class="takeaway">{takeaway}</p>{evidence}
       <div class="comparison">{''.join(panels)}</div></section>"""

sensor_example = section(
    "sensor", "Sensor packet filter", "Sum 16 byte readings at or above 128. A value of 255 marks a fault.",
    "Masking removes the threshold branch. Unrolling removes the loop backedge. All 16 fault checks remain.",
    [("Verified sum", "1,451"), ("Direction misses", "18 â†’ 0"), ("Rocket repeat cycles", "169 â†’ 128")],
    [panel("Before", "C", sensor_before_c, ["for (", "if (x >= 128)"]),
     panel("Before", "ASM", sensor_before_asm, ["bltu", "bnez"]),
     panel("After", "C", sensor_after_c, ["unsigned mask", "sum += x &", "ADD_READING(0)"]),
     panel("After", "ASM", sensor_after_asm, [".irp ", "srli", "neg  ", "and  "])],
)
if sensor_metrics:
    metrics = [
        ("Verified sum", "1,451"),
        ("Conditional branches", sensor_metrics["branches"]),
        ("Direction misses", sensor_metrics["misses"]),
        ("Executed RV64I instructions", sensor_metrics["instructions"]),
        ("Function bytes", sensor_metrics["bytes"]),
    ]
    evidence = f"""<p class="build-proof">
      <a href="/traces/{escape(sensor_metrics['ai_input'])}" target="_blank" rel="noopener">Original JSON sent to Codex</a>
      <a href="/traces/{escape(sensor_metrics['ai_proposal'])}" target="_blank" rel="noopener">Exact Codex proposal compiled for After</a>
    </p>"""
    sensor_example = section(
        "sensor", "Sensor packet Â· compiled Codex comparison",
        "The original C and Codexâ€™s four-way-unrolled C were built with matching RV64I flags.",
        "Clang turns the threshold checks into arithmetic in both versions. The After loop processes four readings per iteration and expands the function body.",
        metrics,
        [panel("Before", "C", sensor_before_c, ["for ("]),
         panel("Before", "ASM", sensor_before_asm, ["bnez"]),
         panel("After", "C", sensor_after_c, ["i += 4", "packet[i +"]),
         panel("After", "ASM", sensor_after_asm, ["bltu"])],
        evidence,
    )
line_example = section(
    "line", "Text line counter", "Count newline bytes in a fixed 128-byte buffer, like the inner scan of wc -l.",
    "Changing the conditional to exit only at the end reduces misses. The added unconditional jump runs 127 times and raises total execution cycles.",
    [("Verified count", "2 newlines"), ("Direction misses", "7 â†’ 1"), ("Rocket first-run cycles", "1,088 â†’ 1,196")],
    [panel("Before", "C", line_before_c, ["while (p != end)"]),
     panel("Before", "ASM", line_before_asm, ["bne "]),
     panel("After", "C", line_after_c, ["for (;;)", "if (p == end)"]),
     panel("After", "ASM", line_after_asm, ["beq ", "j    .Lscan"])],
)

html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RISC-V branch changes Â· Demo code comparison</title>
<style>
:root{color-scheme:dark;--bg:#0c141d;--card:#131f2a;--line:#304050;--ink:#eaf1f7;--muted:#aebdca;--teal:#9de5d8}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 system-ui,sans-serif}
main{max-width:1420px;margin:0 auto;padding:clamp(16px,4vw,56px)}header{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;flex-wrap:wrap;margin-bottom:23px}
h1{font-size:clamp(2rem,4.4vw,3.7rem);line-height:1.02;letter-spacing:-.06em;margin:0}h2{font-size:1.45rem;letter-spacing:-.025em;margin:0}h3,p{margin:0}
[role=tablist]{display:flex;gap:6px;flex-wrap:wrap}.tab{padding:8px 12px;border:1px solid #546577;border-radius:7px;background:#162735;color:var(--ink);cursor:pointer;font:650 .92rem system-ui}
.tab[aria-selected=true]{background:var(--teal);border-color:var(--teal);color:#132d2a}.tab:focus-visible,pre:focus-visible{outline:2px solid #a8e9ff;outline-offset:3px}
.example-head{display:flex;align-items:flex-end;justify-content:space-between;flex-wrap:wrap;gap:14px;margin-bottom:12px}.example-head p{color:var(--muted);margin:.3rem 0 0}
dl{display:flex;flex-wrap:wrap;gap:9px;margin:0}dl div{background:#172632;border:1px solid var(--line);border-radius:8px;padding:6px 11px}dt{color:var(--muted);font-size:.76rem}dd{margin:0;color:var(--ink);font-weight:700;font-variant-numeric:tabular-nums}
.takeaway{border-left:3px solid var(--teal);padding:6px 0 6px 11px;margin:0 0 13px;color:#d6e9ea}
.build-proof{display:flex;flex-wrap:wrap;gap:8px 14px;margin:0 0 12px}.build-proof a{color:#b6e6ee;font-size:.86rem}
.comparison{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;align-items:stretch}
.panel{border:1px solid var(--line);border-radius:10px;background:var(--card);overflow:hidden}.panel h3{display:flex;gap:10px;align-items:center;padding:9px 12px;background:#1d2c38;font-size:.86rem;color:var(--muted)}
.panel h3 span{font-weight:750;color:#ffe1a3}.panel.after h3 span{color:var(--teal)}
pre{margin:0;padding:8px 0 10px;overflow:auto;tab-size:4}code{display:inline-block;width:max-content;min-width:100%;font:clamp(10px,1.45vw,14px)/1.32 ui-monospace,Consolas,monospace}
.code-line{display:inline-block;width:100%;padding:0 12px;border-left:3px solid transparent}.before .change{background:#8d65262a;border-color:#d79845}.after .change{background:#36787329;border-color:#6ac7bb}
.op{color:#a6d8ff}.literal{color:#ffe1a3}.symbol{color:#bde2b5}.foot{margin-top:14px;color:var(--muted);font-size:.84rem}
@media(max-width:580px){main{padding:14px}.panel h3{padding:6px 8px;font-size:.72rem}.code-line{padding:0 5px}.comparison{gap:6px}dl{gap:5px}dl div{padding:4px 7px}}
@media print{:root{color-scheme:light}body,main,.panel,pre{background:white;color:black}.op,.literal,.symbol{color:inherit}[role=tablist]{display:none}.panel h3{color:black;background:#eee}.panel h3 span,.panel.after h3 span,.foot,.takeaway,.example-head p,dd,dt{color:black}.example-head{margin-top:8px}.panel{break-inside:avoid}}

.live{background:#142634;border:1px solid #426175;border-radius:10px;padding:12px 14px;margin:0 0 16px}
.live-top{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between}
.live-status{color:var(--muted);font-size:.86rem;margin-top:6px}.live-status[data-wait="true"]{color:#ffe1a3}
.active-phase{color:#b6e6ee;font-size:.86rem}
.trace-tools{display:flex;align-items:center;flex-wrap:wrap;gap:8px 14px;margin-top:12px}
.trace-tools[hidden]{display:none}.trace-tools a,.ai-links a{color:#b6e6ee;font-size:.86rem}
.trace-tools button{font:inherit;font-size:.86rem;color:#edf5f5;background:#24424c;border:1px solid #63858b;border-radius:5px;padding:5px 9px;cursor:pointer}
.trace-tools button:disabled{cursor:default;opacity:.65}
.ai-review{margin:0 0 18px;padding:10px 14px;border:1px solid #3d6172;border-radius:9px;background:#112433}
.ai-review summary{cursor:pointer;color:#d5f8f5;font-weight:700}
.ai-review p,.ai-links{margin-top:9px;color:var(--muted);font-size:.86rem}
.ai-links{display:flex;flex-wrap:wrap;gap:8px 14px}
.ai-review pre{margin-top:10px;white-space:pre-wrap;overflow-wrap:anywhere;color:#e1edf0}
.follow{display:flex;align-items:center;gap:5px;font-size:.82rem;color:var(--muted)}.follow input{accent-color:var(--teal)}
.result{display:flex;align-items:center;gap:8px 15px;flex-wrap:wrap;margin-top:8px;font-variant-numeric:tabular-nums}
.result[hidden],.live-link[hidden]{display:none}.result code{display:inline;width:auto;min-width:0}.verdict{background:#ccf0bb;color:#193611;border-radius:5px;padding:2px 7px;font-weight:800}.verdict[data-miss="true"]{background:#ffd39b;color:#482c11}
.explanation{color:var(--muted);font-size:.86rem;margin-top:5px}
.panel .code-line.live-line{color:#fff;background:#295a66;border-left-color:#9df7ff;box-shadow:inset 0 0 0 1px #71e1ef55}
.panel.live-panel h3{border-bottom:1px solid #76bfca}
@media print{.live{display:none}}

.heuristics{margin:0 0 18px;background:#112433;border:1px solid #3d6172;border-radius:10px}
.heuristics summary{padding:10px 14px;cursor:pointer;color:#d5f8f5;font-weight:700}
.heuristics summary small{color:var(--muted);font-weight:500;margin-left:8px}
.heur-body{padding:0 14px 14px}
.heur-tabs{display:flex;flex-wrap:wrap;gap:6px;padding-top:2px}
.heur-tab{background:#213646;color:#daeaf2;border:1px solid #446274;border-radius:6px;padding:5px 9px;font:600 .83rem system-ui;cursor:pointer}
.heur-tab[aria-pressed=true]{background:#afece1;color:#133237;border-color:#afece1}
.heur-tab:focus-visible,.heuristics summary:focus-visible{outline:2px solid #a8e9ff;outline-offset:2px}
.heur-tab:disabled{opacity:.55;cursor:default}
.heur-flow[hidden]{display:none}.heur-flow{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(130px,.68fr) auto minmax(0,1fr);align-items:center;gap:7px;margin-top:12px}
.heur-node{padding:9px;border:1px solid #385366;background:#172f40;border-radius:7px;min-width:0}
.heur-node strong{display:block;color:#eaf8ff;font-size:.84rem;margin-bottom:5px}
.heur-node small{display:block;color:var(--muted);font-size:.73rem;margin-top:5px}
.heur-arrow{color:#aae9de;font-weight:800;text-align:center}
.history-bits{display:flex;gap:3px;flex-wrap:nowrap}
.history-bits span{display:grid;place-items:center;min-width:0;width:clamp(12px,2.3vw,26px);aspect-ratio:1;font:700 clamp(10px,1.5vw,15px) ui-monospace,monospace;background:#25475c;border-radius:3px;color:#e7f6ff}
.history-bits .incoming{background:#aaf0d7;color:#14382f;outline:1px solid #abffdf}
.history-bits .outgoing{background:#422f34;color:#ffc2ac}
#heur-index,#heur-bht{color:#c0f7e7;font:700 .89rem ui-monospace,monospace;overflow-wrap:anywhere}
.heur-detail{display:flex;gap:5px 16px;align-items:baseline;flex-wrap:wrap;border-top:1px solid #375369;margin-top:10px;padding-top:8px;color:#dbebf4;font-size:.86rem}
.heur-detail strong{color:#baf0e4}
.heur-detail span{overflow-wrap:anywhere;min-width:0}
@media(max-width:650px){.heur-flow{grid-template-columns:1fr}.heur-arrow{transform:rotate(90deg);line-height:.8;text-align:left;justify-self:start;margin-left:12px}.history-bits span{width:21px}}
@media print{.heuristics{display:none}}
</style></head>
<body><main>
<header><h1>RISC-V branch changes</h1><div role="tablist" aria-label="Demo examples">
<button class="tab" type="button" role="tab" id="tab-sensor" aria-controls="sensor" aria-selected="true">Sensor packet</button>
<button class="tab" type="button" role="tab" id="tab-line" aria-controls="line" aria-selected="false" tabindex="-1">Line counter</button>
</div></header>
<section class="live" aria-label="Live FPGA result">
  <div class="live-top"><h2>Live FPGA UART</h2>
  <label class="follow"><input type="checkbox" id="follow-live" checked> Follow the terminal</label></div>
  <p class="live-status" id="live-status" role="status">Waiting for replay terminalâ€¦</p>
  <p class="active-phase" id="active-phase" hidden></p>
  <div class="result" id="live-result" hidden>
    <strong id="live-phase"></strong><code id="live-pc"></code>
    <span>Predicted <b id="live-predicted"></b></span>
    <span>Actual <b id="live-actual"></b></span>
    <strong class="verdict" id="live-verdict"></strong>
    <code id="live-history"></code>
  </div>
  <p class="explanation" id="live-explanation"></p>
  <div class="trace-tools" id="trace-tools" hidden>
    <a id="trace-before" target="_blank" rel="noopener" hidden>Before trace JSON</a>
    <a id="trace-after" target="_blank" rel="noopener" hidden>After trace JSON</a>
    <button id="ask-ai" type="button" hidden>Ask AI about Before</button>
  </div>
  <a class="live-link" id="live-link" href="http://127.0.0.1:8767/" hidden>Open synchronized view</a>
</section>

<details class="ai-review" id="ai-review" hidden>
  <summary>AI proposal</summary>
  <p id="ai-status" role="status"></p>
  <div class="ai-links">
    <a id="ai-input" target="_blank" rel="noopener" hidden>JSON sent to Codex</a>
    <a id="ai-output" target="_blank" rel="noopener" hidden>Open proposal as text</a>
  </div>
  <pre id="ai-proposal" hidden></pre>
</details>

<details class="heuristics" id="heuristics">
  <summary>Predictor heuristics <small>SW21 Â· LCD and web pages</small></summary>
  <div class="heur-body">
    <div class="heur-tabs" role="group" aria-label="Predictor heuristic">
      <button type="button" class="heur-tab" data-heur="prediction" aria-pressed="true">Prediction</button>
      <button type="button" class="heur-tab" data-heur="result" aria-pressed="false">Result</button>
      <button type="button" class="heur-tab" data-heur="history" aria-pressed="false">History</button>
    </div>
    <div class="heur-flow" id="heur-flow" aria-label="Predictor update from lookup through resolution">
      <div class="heur-node" id="heur-before-node"><strong>History before lookup</strong><div class="history-bits" id="heur-before"></div><small>Newest outcome at left</small></div>
      <span class="heur-arrow" aria-hidden="true">â†’</span>
      <div class="heur-node"><strong id="heur-index">BHT entry</strong><div id="heur-bht">â€”</div><small id="heur-write">Direction bit</small></div>
      <span class="heur-arrow" aria-hidden="true">â†’</span>
      <div class="heur-node"><strong>History after resolution</strong><div class="history-bits" id="heur-after"></div><small id="heur-shift">Recorded outcome enters at left</small></div>
    </div>
    <div class="heur-detail" id="heur-detail" aria-live="polite">Run a trace and press SW23 to get a branch result.</div>
  </div>
</details>
""" + sensor_example + line_example + """
<p class="foot">The compiled sensor comparison uses QEMU for executed RV64I instructions and the FPGA for predictor replay. Line-counter cycle counts come from Rocket simulation.</p>
</main><script>
const tabs = Array.from(document.querySelectorAll('[role=tab]'));
function select(tab, focus = false) {
  for (const item of tabs) {
    const active = item === tab;
    item.setAttribute('aria-selected', active);
    item.tabIndex = active ? 0 : -1;
    document.getElementById(item.getAttribute('aria-controls')).hidden = !active;
  }
  if (focus) tab.focus();
}
tabs.forEach((tab, index) => {
  tab.addEventListener('click', () => select(tab));
  tab.addEventListener('keydown', event => {
    const offsets = {ArrowLeft: -1, ArrowRight: 1};
    if (!(event.key in offsets)) return;
    event.preventDefault();
    select(tabs[(index + offsets[event.key] + tabs.length) % tabs.length], true);
  });
});

const el = id => document.getElementById(id);
const direction = value => value === 'T' ? 'taken' : 'not taken';
let latest = null;
let highlighted = null;
let proposalTrace = null;
let proposalStatus = 'idle';
function clearHighlight() {
  document.querySelectorAll('.live-line').forEach(line => {
    line.classList.remove('live-line');
    line.removeAttribute('aria-current');
  });
  document.querySelectorAll('.live-panel').forEach(panel => panel.classList.remove('live-panel'));
}
function showHighlight(force = false) {
  const phase = currentPhase(latest);
  if (!phase || !el('follow-live').checked) {
    clearHighlight();
    highlighted = null;
    return;
  }
  const result = latest.result;
  const highlight = latest.example + '/' + phase + '/' + (result?.id || '');
  if (highlighted === highlight && !force) return;
  clearHighlight();
  const panel = document.getElementById(latest.example);
  const tab = document.getElementById('tab-' + latest.example);
  if (!panel || !tab) return;
  select(tab);
  const activePanels = [...panel.querySelectorAll('.panel.' + phase)];
  for (const active of activePanels) active.classList.add('live-panel');
  const activeLines = result ?
    activePanels.flatMap(active => [...active.querySelectorAll('[data-site~="' + result.site + '"]')]) : [];
  for (const line of activeLines) {
    line.classList.add('live-line');
    line.setAttribute('aria-current', 'step');
  }
  if (activeLines[0] && !heuristicMenu.open) {
    activeLines[0].scrollIntoView({block:'nearest',inline:'nearest'});
  }
  highlighted = highlight;
}

function currentPhase(state) {
  return ['starting', 'waiting', 'running', 'complete'].includes(state?.status) ? state.phase : null;
}

function fileLink(id, name) {
  const link = el(id);
  link.hidden = !name;
  if (name) link.href = '/traces/' + encodeURIComponent(name);
}

function showProposal(job) {
  proposalStatus = job.status;
  el('ai-review').hidden = job.status === 'idle';
  el('ask-ai').disabled = ['running', 'complete'].includes(job.status);
  fileLink('ai-input', job.input_file);
  fileLink('ai-output', job.proposal_file);
  el('ai-proposal').hidden = !job.proposal;
  el('ai-proposal').textContent = job.proposal || '';
  const coverage = job.captured_records + ' of ' + job.expected_records + ' Before records.';
  el('ai-status').textContent = job.status === 'running' ?
    'Codex is reviewing ' + coverage : job.status === 'complete' ?
    'Proposal based on ' + coverage + ' The prepared After trace is available through SW20.' :
    job.error || '';
}

async function requestProposal(name, method = 'GET') {
  if (name !== proposalTrace) return;
  try {
    const response = await fetch('/ai/' + encodeURIComponent(name), { method, cache: 'no-store' });
    if (!response.ok) throw Error(response.statusText);
    const job = await response.json();
    if (name !== proposalTrace) return;
    showProposal(job);
    if (job.status === 'running') window.setTimeout(() => requestProposal(name), 850);
  } catch {
    if (name === proposalTrace) showProposal({status:'error', error:'The AI request could not reach the demo runner.'});
  }
}

function showTraceLinks(state) {
  const files = state.traces?.[state.example] || {};
  el('trace-tools').hidden = !files.before && !files.after;
  fileLink('trace-before', files.before);
  fileLink('trace-after', files.after);
  el('ask-ai').hidden = !files.before;
  if ((files.before || null) !== proposalTrace) {
    proposalTrace = files.before || null;
    el('ai-review').open = false;
    showProposal({status:'idle'});
    if (proposalTrace) requestProposal(proposalTrace);
  }
}

el('ask-ai').addEventListener('click', () => {
  if (!proposalTrace || proposalStatus === 'running') return;
  el('ai-review').hidden = false;
  el('ai-review').open = true;
  el('ai-status').textContent = 'Sending the Before trace and function to Codexâ€¦';
  el('ask-ai').disabled = true;
  requestProposal(proposalTrace, 'POST');
});

const heuristicMenu = el('heuristics');
const heuristicButtons = Array.from(document.querySelectorAll('[data-heur]'));
const heuristicNames = {prediction:'Prediction',result:'Direction result',history:'History update'};
let heuristic = 'prediction';
let selectedBranch = null;
let seenPage = null;

function renderBits(id, bits, highlightedIndex, className) {
  const boxes = Array.from(bits || 'Â·Â·Â·Â·Â·Â·Â·Â·', (bit, index) => {
    const box = document.createElement('span');
    box.textContent = bit;
    if (index === highlightedIndex) box.className = className;
    return box;
  });
  const field = el(id);
  field.replaceChildren(...boxes);
  field.setAttribute('aria-label', (bits || 'Unavailable').split('').join(' '));
}

function showHeuristic() {
  const result = latest?.result;
  const branch = result?.kind === 'BRANCH';
  for (const button of heuristicButtons) {
    button.setAttribute('aria-pressed', button.dataset.heur === heuristic);
    button.disabled = !result;
  }
  el('heur-flow').hidden = !result;
  const detail = el('heur-detail');
  if (!result) {
    detail.textContent = 'Run a trace and press SW23 to get a branch result.';
    return;
  }
  renderBits('heur-before', result.history, branch ? 7 : -1, 'outgoing');
  renderBits('heur-after', result.history_after, branch ? 0 : -1, 'incoming');
  el('heur-index').textContent = branch ? 'BHT entry ' + result.index : 'BHT bypassed';
  el('heur-bht').textContent = branch ? (result.predicted === 'T' ? '1' : '0') + ' â†’ ' + (result.actual === 'T' ? '1' : '0') : 'Unchanged';
  el('heur-write').textContent = branch ? 'Prediction bit â†’ trained bit' : 'Unconditional transfer';
  el('heur-shift').textContent = branch ? 'Insert actual outcome; drop oldest bit' : 'Unconditional transfer leaves direction history unchanged';

  let description;
  switch (heuristic) {
    case 'history':
      description = branch ? 'The fetch address and eight history bits select entry ' + result.index + '. The resolved outcome shifts in at the left.' :
        'A direct jump does not train a direction-table entry or shift the history.';
      break;
    case 'result':
      description = 'Predicted ' + direction(result.predicted) + ' Â· actual ' + direction(result.actual) + ' Â· ' + result.verdict;
      break;
    default:
      description = result.pc + ' Â· ' + (branch ? 'entry ' + result.index + ' predicted ' + direction(result.predicted) : 'unconditional transfer');
  }
  const heading = document.createElement('strong');
  heading.textContent = heuristicNames[heuristic];
  const explanation = document.createElement('span');
  explanation.textContent = description;
  detail.replaceChildren(heading, explanation);
}

function followHardware(state) {
  const branchId = state.result?.id;
  if (selectedBranch !== branchId) {
    selectedBranch = branchId;
    heuristic = 'prediction';
  }
  const message = state.page_event;
  if (message && message.id !== seenPage && message.result === branchId && heuristicNames[message.page]) {
    seenPage = message.id;
    heuristic = message.page;
    heuristicMenu.open = true;
  }
  if (state.status === 'reset') heuristicMenu.open = false;
  showHeuristic();
}

for (const button of heuristicButtons) {
  button.addEventListener('click', () => {
    heuristic = button.dataset.heur;
    showHeuristic();
  });
}
showHeuristic();

function updateLive(state) {
  if (latest?.revision === state.revision && latest) return;
  latest = state;
  const phase = currentPhase(state);
  const phaseName = phase === 'after' ? 'After' : 'Before';
  el('active-phase').hidden = !phase;
  el('active-phase').textContent = phase ? phaseName + ' code active Â· SW20 switches version' : '';
  const status = el('live-status');
  status.dataset.wait = state.status === 'waiting';
  status.textContent = state.status === 'waiting' ?
    'Branch ready Â· Event ' + state.pending.seq + ' of ' + state.pending.total + ' Â· SW23 step / SW4 high auto' :
    state.status === 'starting' ? 'Resetting the predictor for the selected trace.' :
    state.status === 'running' ? 'Receiving FPGA predictions over UART.' :
    state.status === 'complete' ? 'Trace complete. Open its JSON or press SW20 to switch code.' :
    state.status === 'reset' ? 'SW22 reset Â· Choose an example in the terminal.' :
    state.status === 'stopped' ? 'Replay stopped. Choose a run in the terminal.' :
    state.status === 'error' ? state.error : 'Choose an example in the synced replay terminal.';
  const result = state.result;
  el('live-result').hidden = !result;
  el('live-explanation').textContent = result ? result.explanation : '';
  if (result) {
    el('live-phase').textContent = phaseName + ' Â· ' + result.seq + '/' + result.total;
    el('live-pc').textContent = result.pc;
    el('live-predicted').textContent = direction(result.predicted);
    el('live-actual').textContent = direction(result.actual);
    el('live-verdict').textContent = result.verdict;
    el('live-verdict').dataset.miss = result.verdict === 'MISS';
    el('live-history').textContent = 'H=' + result.history + ' I=' + result.index;
  }
  followHardware(state);
  showHighlight();
  showTraceLinks(state);
}
el('follow-live').addEventListener('change', () => showHighlight(true));
if (window.location.protocol === 'file:') {
  el('live-status').textContent = 'Saved comparison. The synchronized view follows the physical FPGA terminal.';
  el('live-link').hidden = false;
  el('follow-live').disabled = true;
} else {
  async function poll() {
    try {
      const response = await fetch('/live-state', {cache: 'no-store'});
      if (!response.ok) throw Error(response.statusText);
      updateLive(await response.json());
    } catch {
      el('live-status').textContent = 'Live feed disconnected. Waiting to reconnectâ€¦';
      el('live-status').dataset.wait = false;
      el('active-phase').hidden = true;
      clearHighlight();
      highlighted = null;
      latest = null;
    } finally {
      window.setTimeout(poll, 140);
    }
  }
  poll();
}
</script></body></html>"""

Path(sys.argv[1]).write_text(html, encoding="utf-8")


