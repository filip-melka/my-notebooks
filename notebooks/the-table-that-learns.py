# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "marimo>=0.25.2",
#     "anywidget>=0.11",
#     "traitlets>=5.16",
# ]
# ///

import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", html_head_file="head.html", app_title="The Table That Learns")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import anywidget
    import traitlets

    return anywidget, mo, traitlets


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # The Table That Learns (And Where It Breaks)

    This is a brief introduction to reinforcement learning (RL), which is a type of machine learning where a computer program (called an _agent_) learns how to make decisions on its own by interacting with its environment and receiving _rewards_ or _penalties_ for its actions.

    In this notebook, we cover:

    - **The building blocks:** agent, environment, state, action, reward and episode
    - **Q-values and the Bellman equation:** what each move is worth, and how that depends on the next step
    - **Q-learning:** filling in a Q-table from experience (TD error, learning rate, bootstrapping, exploration)

    We'll start with a simple game, and by the end we'll build a program that teaches itself to play Snake. We'll also see why the table stops working on bigger boards.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## A Key and a Door

    We start with a very simple game. You're placed into a corridor and need to escape. On one side are locked doors, while on the other is a pit. Your task is to find a key to unlock the doors and escape while not falling into the pit.
    """)
    return


@app.cell(hide_code=True)
def _():
    # The corridor's rules and number formatting in JavaScript, shared by the
    # widgets below.
    corridor_js = """
    const QT_N = 6, QT_PIT = 0, QT_KEY = 1, QT_DOORS = 5;
    const QT_ARROW = ["←", "→"];

    // q[key][cell][action] with key 0/1 and action 0 = ←, 1 = →.
    const qtZeros = () => [0, 1].map(() => Array.from({ length: QT_N }, () => [0, 0]));
    const qtTerminal = (c) => c === QT_PIT || c === QT_DOORS;

    // The same rules as the corridor game, as a pure function.
    function qtStep(cell, key, a) {
      let next = Math.min(QT_N - 1, Math.max(0, cell + (a ? 1 : -1)));
      const bumped = next === QT_DOORS && !key;
      if (bumped) next = cell;
      const done = qtTerminal(next);
      const r = next === QT_PIT ? -10 : next === QT_DOORS ? 10 : -1;
      return { cell: next, key: key || next === QT_KEY, r, done, bumped };
    }

    // Numbers: at most `d` decimals, a real minus sign, no "−0".
    function qtF(v, d = 2) {
      const r = Number(v.toFixed(d));
      return r === 0 ? "0" : (r < 0 ? "−" : "") + Math.abs(r);
    }
    const qtR = (v) => (v > 0 ? "+" : "") + qtF(v);  // rewards
    const qtS = (c, k) => `cell ${c}, ${k ? "key" : "no key"}`;

    // Green for good values, red for bad ones, like the tables in the text.
    function qtColor(v) {
      const a = Math.min(1, Math.abs(v) / 10) * 0.45;
      return v > 0 ? `rgba(22, 163, 74, ${a})` : v < 0 ? `rgba(220, 38, 38, ${a})` : "transparent";
    }

    const qtKeyIcon = (w, has = true) => `
      <svg viewBox="0 0 48 24" width="${w}" aria-hidden="true" fill="none"
           ${has ? 'stroke="#e0b020" stroke-width="4"'
                 : 'stroke="currentColor" stroke-opacity="0.45" stroke-width="3" stroke-dasharray="4 3"'}>
        <circle cx="10" cy="12" r="7.5"/>
        <path d="M17 12h27M36 12v7M42 12v5" stroke-linecap="round"/>
      </svg>`;
    """
    return (corridor_js,)


@app.cell(hide_code=True)
def _(anywidget, corridor_js, traitlets):
    class AgentLoop(anywidget.AnyWidget):
        """The agent–environment loop, one step at a time. The reader picks the
        action; the environment answers with a reward and the next state, and
        each step is logged as a row (s, a, r, s′)."""

        _esm = corridor_js + """
        const COL = { a: "#5670d8", r: "#d97706", s2: "#16a34a" };
        const LOG_ROWS = 5;
        const keyIcon = (w) => `<svg viewBox="0 0 48 24" width="${w}" aria-hidden="true" fill="none"
          stroke="#e0b020" stroke-width="4"><circle cx="10" cy="12" r="7.5"/>
          <path d="M17 12h27M36 12v7M42 12v5" stroke-linecap="round"/></svg>`;
        const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

        function render({ el }) {
          el.innerHTML = `
            <div class="al" tabindex="0" aria-label="Agent and environment. Use the buttons or the arrow keys to take a step.">
              <div class="al-loop">
                <div class="al-box">
                  <div class="al-ball"></div>
                  <div class="al-title">Agent</div>
                  <div class="al-sees">sees <b class="al-state"></b></div>
                  <div class="al-btns">
                    <button data-a="0">← left</button><button data-a="1">right →</button>
                  </div>
                </div>
                <div class="al-lanes">
                  <div class="al-lane al-act">
                    <span class="al-lab">action <b class="al-a">a</b></span>
                    <div class="al-line right"></div>
                  </div>
                  <div class="al-lane al-ret">
                    <div class="al-line left"></div>
                    <span class="al-lab">reward <b class="al-r">r</b> and next state <b class="al-s2">s′</b></span>
                  </div>
                </div>
                <div class="al-box">
                  <div class="al-title">Environment</div>
                  <div class="al-track">
                    ${Array.from({ length: QT_N }, (_, i) => `
                      <div class="al-cell ${i === QT_PIT ? "pit" : i === QT_DOORS ? "doors" : ""}">
                        ${i === QT_KEY ? `<span class="al-key">${keyIcon(18)}</span>` : ""}
                      </div>`).join("")}
                    <div class="al-agent"><span class="al-carry">${keyIcon(14)}</span></div>
                  </div>
                  <div class="al-note">corridor, key, pit, doors, rules</div>
                </div>
              </div>
              <div class="al-log-head">
                <span>Every step gives the agent one row of experience:</span>
                <button data-x="reset">↺ Restart</button>
              </div>
              <table class="al-log">
                <thead><tr><th>step</th><th>state s</th><th>action a</th><th>reward r</th><th>next state s′</th></tr></thead>
                <tbody></tbody>
              </table>
            </div>`;

          const $ = (s) => el.querySelector(s);
          const root = $(".al"), tbody = $(".al-log tbody");
          let cell, key, done, steps, busy, rows;

          function draw() {
            $(".al-state").textContent = done ? "the episode is over" : qtS(cell, key);
            $(".al-agent").style.setProperty("--pos", cell);
            $(".al-agent").classList.toggle("has-key", key);
            $(".al-agent").classList.toggle("gone", done);
            $(".al-key").classList.toggle("taken", key);
            el.querySelectorAll("[data-a]").forEach((b) => (b.disabled = done || busy));
            tbody.innerHTML = rows.length
              ? rows.join("")
              : `<tr><td colspan="5" class="al-empty">Press ← or → to take a step.</td></tr>`;
          }

          function reset() {
            cell = 2; key = false; done = false; steps = 0; busy = false; rows = [];
            for (const lane of [".al-act", ".al-ret"]) $(lane).classList.remove("on");
            $(".al-a").textContent = "a";
            $(".al-r").textContent = "r";
            $(".al-s2").textContent = "s′";
            draw();
          }

          async function step(a) {
            if (done || busy) return;
            busy = true;
            const s = qtS(cell, key);
            // 1. The agent sends its action to the environment.
            $(".al-ret").classList.remove("on");
            $(".al-a").textContent = QT_ARROW[a];
            $(".al-r").textContent = "r";
            $(".al-s2").textContent = "s′";
            $(".al-act").classList.add("on");
            draw();
            await sleep(450);
            // 2. The environment applies its rules and answers.
            const t = qtStep(cell, key, a);
            cell = t.cell; key = t.key; done = t.done; steps += 1;
            const s2 = t.done ? (t.cell === QT_PIT ? "pit (end)" : "doors (end)") : qtS(t.cell, t.key);
            $(".al-act").classList.remove("on");
            $(".al-r").textContent = qtR(t.r);
            $(".al-s2").textContent = s2;
            $(".al-ret").classList.add("on");
            rows.unshift(`<tr class="new"><td>${steps}</td><td>${s}</td>
              <td style="color:${COL.a}">${QT_ARROW[a]}</td>
              <td style="color:${COL.r}">${qtR(t.r)}</td>
              <td style="color:${COL.s2}">${s2}${t.bumped ? " (bumped)" : ""}</td></tr>`);
            rows = rows.slice(0, LOG_ROWS).map((r, i) => (i ? r.replace(' class="new"', "") : r));
            busy = false;
            draw();
          }

          el.querySelectorAll("[data-a]").forEach((b) =>
            b.addEventListener("click", () => step(+b.dataset.a)));
          $('[data-x="reset"]').addEventListener("click", () => { reset(); root.focus(); });
          root.addEventListener("keydown", (e) => {
            if (e.key === "ArrowLeft") step(0);
            else if (e.key === "ArrowRight") step(1);
            else if (e.key === "r" || e.key === "R") reset();
            else return;
            e.preventDefault();
          });
          reset();
        }
        export default { render };
        """

        _css = """
        .al { display: flex; flex-direction: column; gap: 12px; outline: none;
              font-family: system-ui, sans-serif; }
        .al-loop { display: grid; grid-template-columns: auto 1fr auto; align-items: stretch; }
        .al-box { display: flex; flex-direction: column; align-items: center; gap: 8px;
                  padding: 14px 16px; border: 1px solid #8885; border-radius: 14px;
                  background: #8881; min-width: 150px; }
        .al-title { font-weight: 600; font-size: 15px; }
        .al-ball { width: 30px; height: 30px; border-radius: 50%;
                   background: radial-gradient(circle at 38% 35%, #8ea6ff, #6b8afd 60%, #5670d8);
                   box-shadow: 0 2px 6px #0004; }
        .al-sees { font-size: 13px; opacity: 0.75; text-align: center; }
        .al-btns { display: flex; gap: 6px; margin-top: 2px; }
        .al button { font: inherit; font-size: 13px; padding: 5px 10px; border-radius: 8px;
                     border: 1px solid #8886; background: transparent; color: inherit; cursor: pointer; }
        .al button:hover:not(:disabled) { background: #8882; }
        .al button:disabled { opacity: 0.4; cursor: default; }

        .al-lanes { display: flex; flex-direction: column; justify-content: center;
                    gap: 30px; padding: 0 10px; min-width: 180px; }
        .al-lane { display: flex; flex-direction: column; gap: 6px; text-align: center;
                   font-size: 13px; --c: #8888; }
        .al-lab { white-space: nowrap; opacity: 0.8; }
        .al-lab b { font-variant-numeric: tabular-nums; }
        .al-line { position: relative; height: 2px; background: var(--c); margin: 0 6px;
                   transition: background 0.2s; }
        .al-line::after { content: ""; position: absolute; top: -5px;
                          border-top: 6px solid transparent; border-bottom: 6px solid transparent; }
        .al-line.right::after { right: -6px; border-left: 10px solid var(--c); }
        .al-line.left::after { left: -6px; border-right: 10px solid var(--c); }
        .al-act.on { --c: #5670d8; }
        .al-act.on .al-a { color: #5670d8; }
        .al-ret.on { --c: #d97706; }
        .al-ret.on .al-r { color: #d97706; }
        .al-ret.on .al-s2 { color: #16a34a; }
        .al-lane.on .al-line { height: 3px; }

        .al-track { position: relative; display: grid; grid-template-columns: repeat(6, 30px); gap: 4px; }
        .al-cell { width: 30px; height: 30px; border-radius: 7px; border: 1px solid #8884;
                   background: #8881; display: flex; align-items: center; justify-content: center; }
        .al-cell.pit { background: #3b3f4a; border-color: transparent; }
        .al-cell.doors { background: #8a5a33; border-color: transparent; }
        .al-key { display: flex; transition: opacity 0.25s; }
        .al-key.taken { opacity: 0.15; }
        .al-agent { --pos: 2; position: absolute; top: 8px; width: 16px; height: 16px;
                    left: calc(var(--pos) * 34px + 7px); border-radius: 50%;
                    background: radial-gradient(circle at 38% 35%, #8ea6ff, #6b8afd 60%, #5670d8);
                    box-shadow: 0 1px 4px #0005;
                    transition: left 0.25s ease, opacity 0.3s, transform 0.3s; }
        .al-agent.gone { opacity: 0; transform: scale(0.4); }
        .al-carry { position: absolute; right: -11px; top: -8px; display: flex; opacity: 0;
                    transition: opacity 0.2s; }
        .al-agent.has-key .al-carry { opacity: 1; }
        .al-note { font-size: 12px; opacity: 0.55; }

        .al-log-head { display: flex; align-items: center; justify-content: space-between;
                       gap: 10px; font-size: 14px; opacity: 0.85; }
        .al-log { border-collapse: collapse; font-size: 14px; width: 100%;
                  font-variant-numeric: tabular-nums; }
        .al-log th { font-weight: 500; font-size: 12px; opacity: 0.6; text-align: left;
                     padding: 4px 10px; border-bottom: 1px solid #8884; }
        .al-log td { padding: 5px 10px; border-bottom: 1px solid #8882; }
        .al-log tr.new td { animation: al-new 0.8s ease-out; }
        @keyframes al-new { from { background: #e0b02033; } to { background: transparent; } }
        .al-empty { opacity: 0.55; text-align: center; }
        """

    class AnnotatedEquation(anywidget.AnyWidget):
        """A KaTeX equation with highlighted terms, each with a note and an
        arrow pointing at it. Mark the terms with `\\ann{i}{...}`, where `i`
        indexes `notes`; each note is {"text", "color", "side": "top"|"bottom"}."""

        latex = traitlets.Unicode().tag(sync=True)
        notes = traitlets.List().tag(sync=True)

        _esm = """
        const KATEX = "https://cdn.jsdelivr.net/npm/katex@0.16.22/dist";
        let katexPromise;
        const loadKatex = () => (katexPromise ??= import(`${KATEX}/katex.mjs`).then((m) => m.default));

        // The stylesheet goes in the page, and also in our shadow root if we
        // are rendered inside one.
        function addCss(el) {
          const root = el.getRootNode();
          for (const target of root instanceof ShadowRoot ? [document.head, root] : [document.head]) {
            if (target.querySelector?.("link[data-ae-katex]")) continue;
            const link = document.createElement("link");
            link.rel = "stylesheet";
            link.href = `${KATEX}/katex.min.css`;
            link.dataset.aeKatex = "";
            target.appendChild(link);
          }
        }

        const tint = (c, p) => `color-mix(in srgb, ${c} ${p}%, transparent)`;

        async function render({ model, el }) {
          addCss(el);
          el.innerHTML = `<div class="ae"><svg class="ae-arrows" aria-hidden="true"></svg><div class="ae-eq"></div></div>`;
          const box = el.querySelector(".ae"), eq = el.querySelector(".ae-eq"), svg = el.querySelector(".ae-arrows");
          const katex = await loadKatex();
          const notes = model.get("notes");
          const tex = model.get("latex").replace(/\\\\ann\\{(\\d+)\\}\\{/g, "\\\\htmlClass{ae-term ae-$1}{");
          katex.render(tex, eq, {
            displayMode: true, throwOnError: false, strict: false,
            trust: (ctx) => ctx.command === "\\\\htmlClass",
          });

          const els = notes.map((n, i) => {
            const term = eq.querySelector(`.ae-${i}`);
            if (term) {
              term.style.background = tint(n.color, 22);
              term.style.borderRadius = "6px";
              term.style.padding = "2px 3px";
              term.style.boxShadow = `0 0 0 1px ${tint(n.color, 55)}`;
            }
            const note = document.createElement("div");
            note.className = "ae-note";
            note.textContent = n.text;
            note.style.color = n.color;
            note.style.background = tint(n.color, 12);
            note.style.borderColor = tint(n.color, 45);
            box.appendChild(note);
            return { term, note, side: n.side || "top", color: n.color };
          });

          const GAP = 38;  // room for the arrow between a note and its term
          function layout() {
            const tallest = (side) => Math.max(0, ...els.filter((e) => e.side === side).map((e) => e.note.offsetHeight));
            const top = tallest("top"), bottom = tallest("bottom");
            box.style.paddingTop = `${top ? top + GAP : 8}px`;
            box.style.paddingBottom = `${bottom ? bottom + GAP : 8}px`;
            const b = box.getBoundingClientRect();
            svg.setAttribute("viewBox", `0 0 ${b.width} ${b.height}`);
            svg.innerHTML = "";
            for (const { term, note, side, color } of els) {
              if (!term) continue;
              const t = term.getBoundingClientRect();
              const cx = t.left - b.left + t.width / 2;
              const w = note.offsetWidth, h = note.offsetHeight;
              const x = Math.max(0, Math.min(b.width - w, cx - w / 2));
              const y = side === "top" ? t.top - b.top - GAP - h : t.bottom - b.top + GAP;
              note.style.left = `${x}px`;
              note.style.top = `${y}px`;
              const [y1, y2] = side === "top" ? [y + h + 2, t.top - b.top - 6] : [y - 2, t.bottom - b.top + 6];
              const dir = side === "top" ? 1 : -1;
              svg.insertAdjacentHTML("beforeend", `
                <line x1="${cx}" y1="${y1}" x2="${cx}" y2="${y2 - dir * 7}" stroke="${color}" stroke-width="2.2"/>
                <path d="M${cx - 6} ${y2 - dir * 9} L${cx} ${y2} L${cx + 6} ${y2 - dir * 9}z" fill="${color}"/>`);
            }
          }
          layout();
          document.fonts?.ready.then(layout);
          const ro = new ResizeObserver(layout);
          ro.observe(eq);
          return () => ro.disconnect();
        }
        export default { render };
        """

        _css = """
        .ae { position: relative; font-size: 1.35em; }
        .ae-eq { position: relative; z-index: 1; }
        .ae-eq .katex-display { margin: 0; }
        .ae-arrows { position: absolute; inset: 0; width: 100%; height: 100%;
                     pointer-events: none; overflow: visible; }
        .ae-note { position: absolute; max-width: 230px; padding: 7px 12px;
                   border: 1px solid; border-radius: 10px; text-align: center;
                   font: 500 14px/1.35 system-ui, sans-serif; }
        """

    return AgentLoop, AnnotatedEquation


@app.cell(hide_code=True)
def _(anywidget, corridor_js, traitlets):
    class QLearningGame(anywidget.AnyWidget):
        """The complete example: an agent plays the corridor on its own and
        learns its Q-table with TD updates as it goes. The environment is on
        the left, the live Q-table on the right.

        The agent always takes the move with the higher Q-value (a tie is broken
        at random). γ and α are set with the widget's own sliders, so changing
        them never restarts the training. The table and the total reward of
        each episode are synced back to Python as `q` and `episode_rewards`.
        """

        gamma = traitlets.Float(1.0).tag(sync=True)
        alpha = traitlets.Float(0.5).tag(sync=True)
        q = traitlets.List().tag(sync=True)
        episode_rewards = traitlets.List(traitlets.Float()).tag(sync=True)

        _esm = corridor_js + """
        const START = 2, MAX_STEPS = 20, DELAY = 350, BEST = 6;
        // The states the agent can stand in, as in the tables in the text.
        const STATES = [[2, 0], [3, 0], [4, 0], [1, 1], [2, 1], [3, 1], [4, 1]];
        const OUT = {
          escaped: { color: "#16a34a", text: "escaped" },
          pit: { color: "#dc2626", text: "fell into the pit" },
          timeout: { color: "#8a8f99", text: "ran out of steps" },
        };

        // A small plot of the total reward of every episode.
        function chartSvg(history) {
          const W = 280, H = 72, L = 24, R = 26, T = 6, B = 6, lo = -30, hi = 10;
          const slots = Math.max(20, history.length);
          const x = (i) => L + ((i + 0.5) / slots) * (W - L - R);
          const y = (v) => T + ((hi - v) / (hi - lo)) * (H - T - B);
          const ticks = [-30, 0, 10].map((v) => `
            <line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="${v === 0 ? "zero" : "grid"}"/>
            <text x="${L - 5}" y="${y(v)}" class="tick">${qtF(v)}</text>`).join("");
          const pts = history.map((h, i) => `${x(i)},${y(h.total)}`).join(" ");
          const r = history.length > 150 ? 1.2 : history.length > 50 ? 1.8 : 2.6;
          const dots = history.map((h, i) =>
            `<circle cx="${x(i)}" cy="${y(h.total)}" r="${r}" fill="${OUT[h.outcome].color}"><title>Episode ${i + 1}: ${qtR(h.total)}</title></circle>`).join("");
          return `
            <svg viewBox="0 0 ${W} ${H}" class="qg-svg" role="img" aria-label="Total reward per episode">
              ${ticks}
              <line x1="${L}" x2="${W - R}" y1="${y(BEST)}" y2="${y(BEST)}" class="best"/>
              ${history.length > 1 && history.length <= 50 ? `<polyline points="${pts}" class="line"/>` : ""}${dots}
              ${history.length ? `<text x="${W - R + 4}" y="${H - B}" class="count">${history.length}</text>` : ""}
            </svg>`;
        }

        function render({ model, el }) {
          el.innerHTML = `
            <div class="qg">
              <div class="qg-env">
                <div class="qg-track">
                  ${Array.from({ length: QT_N }, (_, i) => `
                    <div class="qg-cell ${i === QT_PIT ? "pit" : i === QT_DOORS ? "doors" : ""}">
                      ${i === QT_PIT ? "pit" : i === QT_DOORS ? "doors" : i === QT_KEY ? `<span class="qg-key">${qtKeyIcon(26)}</span>` : ""}
                    </div>`).join("")}
                  <div class="qg-agent"><span class="qg-carry">${qtKeyIcon(16)}</span></div>
                </div>
                <div class="qg-status"></div>
                <div class="qg-bar">
                  <button data-x="play" class="qg-primary">▶ Play</button>
                  <button data-x="step">Step</button>
                  <button data-x="fast">+100 episodes</button>
                  <button data-x="reset">↺ Reset</button>
                </div>
                <div class="qg-sliders">
                  <label>discount γ
                    <input type="range" data-p="gamma" min="0" max="1" step="0.05"><output data-o="gamma"></output></label>
                  <label>learning rate α
                    <input type="range" data-p="alpha" min="0.05" max="1" step="0.05"><output data-o="alpha"></output></label>
                </div>
                <div class="qg-chart-head">total reward per episode <span>· dashed: best (+${BEST})</span></div>
                <div class="qg-chart"></div>
              </div>
              <table class="qg-q" aria-label="Q-table">
                <thead><tr><th>state</th><th>←</th><th>→</th></tr></thead>
                <tbody>${STATES.map(([c, k], i) => `
                  ${i && k !== STATES[i - 1][1] ? '<tr class="gap" aria-hidden="true"><td colspan="3"></td></tr>' : ""}
                  <tr data-c="${c}" data-k="${k}">
                    <th><div><span class="qg-badge">${c}</span>${qtKeyIcon(26, k)}</div></th>
                    <td data-a="0"></td><td data-a="1"></td>
                  </tr>`).join("")}
                </tbody>
              </table>
            </div>`;

          const $ = (s) => el.querySelector(s);
          const agentEl = $(".qg-agent"), playBtn = $('[data-x="play"]');
          const params = { gamma: model.get("gamma"), alpha: model.get("alpha") };
          let q = qtZeros(), cell, key, steps, total, ended, history = [], timer = null, last = null;

          function startEpisode() { cell = START; key = false; steps = 0; total = 0; ended = null; }

          // Greedy: the move with the higher Q-value, a tie broken at random.
          function choose() {
            const [l, r] = q[+key][cell];
            return l === r ? (Math.random() < 0.5 ? 0 : 1) : l > r ? 0 : 1;
          }

          // One step: move, then a TD update of the move just made. After an
          // episode ends, the next call starts a new one, so the final
          // position stays on screen for a moment.
          function tick(quiet = false) {
            if (ended) { startEpisode(); last = null; return; }
            const a = choose();
            const t = qtStep(cell, key, a);
            const next = t.done ? 0 : Math.max(...q[+t.key][t.cell]);
            const target = t.r + params.gamma * next;
            q[+key][cell][a] += params.alpha * (target - q[+key][cell][a]);
            last = { cell, key, a };
            cell = t.cell; key = t.key; steps += 1; total += t.r;
            // Running out of steps cuts the episode short; the update above
            // still looked ahead, because the corridor itself didn't end.
            ended = t.done ? (t.cell === QT_PIT ? "pit" : "escaped") : steps >= MAX_STEPS ? "timeout" : null;
            if (ended) {
              history.push({ total, outcome: ended });
              if (!quiet) episodesChanged();
            }
          }

          // Redraw the chart and send the table and rewards to Python.
          function episodesChanged() {
            $(".qg-chart").innerHTML = chartSvg(history);
            model.set("episode_rewards", history.map((h) => h.total));
            model.set("q", q.map((row) => row.map((v) => v.slice())));
            model.save_changes();
          }

          function draw() {
            agentEl.style.setProperty("--pos", cell);
            agentEl.classList.toggle("has-key", key);
            agentEl.classList.toggle("fell", ended === "pit");
            agentEl.classList.toggle("escaped", ended === "escaped");
            $(".qg-key").classList.toggle("taken", key);
            const ep = history.length + (ended ? 0 : 1);
            $(".qg-status").innerHTML = ended
              ? `<b style="color:${OUT[ended].color}">Episode ${ep}: ${OUT[ended].text}, total ${qtR(total)}</b>`
              : `Episode ${ep} · step ${steps} · reward ${qtR(total)}`;

            el.querySelectorAll(".qg-q tr[data-c]").forEach((tr) => {
              const c = +tr.dataset.c, k = +tr.dataset.k, vals = q[k][c];
              tr.classList.toggle("current", !ended && c === cell && k === +key);
              tr.querySelectorAll("td").forEach((td) => {
                const a = +td.dataset.a, v = vals[a];
                td.textContent = qtF(v, 1);
                td.style.background = qtColor(v);
                td.classList.toggle("best", v > vals[1 - a]);
                const updated = last && last.cell === c && +last.key === k && last.a === a;
                td.classList.remove("flash");
                if (updated) { void td.offsetWidth; td.classList.add("flash"); }
              });
            });
          }

          function stop() { clearTimeout(timer); timer = null; playBtn.textContent = "▶ Play"; }
          function loop() { tick(); draw(); timer = setTimeout(loop, DELAY); }
          playBtn.addEventListener("click", () => {
            if (timer) return stop();
            playBtn.textContent = "❚❚ Pause";
            loop();
          });
          $('[data-x="step"]').addEventListener("click", () => { stop(); tick(); draw(); });
          $('[data-x="fast"]').addEventListener("click", () => {
            stop();
            const goal = history.length + 100;
            while (history.length < goal) tick(true);  // every episode ends within MAX_STEPS
            last = null;
            episodesChanged();
            draw();
          });
          $('[data-x="reset"]').addEventListener("click", () => {
            stop();
            q = qtZeros(); history = []; last = null;
            startEpisode();
            episodesChanged();
            draw();
          });

          for (const p of ["gamma", "alpha"]) {
            const input = $(`[data-p="${p}"]`), out = $(`[data-o="${p}"]`);
            input.value = params[p];
            out.textContent = params[p].toFixed(2);
            input.addEventListener("input", () => {
              params[p] = +input.value;
              out.textContent = params[p].toFixed(2);
              model.set(p, params[p]);
              model.save_changes();
            });
          }

          startEpisode();
          $(".qg-chart").innerHTML = chartSvg(history);
          draw();
          return stop;  // stop the loop if the widget is removed
        }
        export default { render };
        """

        _css = """
        .qg { display: flex; flex-wrap: wrap; gap: 32px; align-items: flex-start; justify-content: center;
              font-family: system-ui, sans-serif; }
        .qg-env { flex: 1 1 300px; max-width: 440px; display: flex; flex-direction: column; gap: 10px; }

        .qg-track { position: relative; display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; }
        .qg-cell { aspect-ratio: 1; border-radius: 10px; border: 1px solid #8884; background: #8881;
                   display: flex; align-items: center; justify-content: center; font-size: 12px; }
        .qg-cell.pit { background: #3b3f4a; border-color: transparent; color: #f1f1f4; }
        .qg-cell.doors { background: #8a5a33; border-color: transparent; color: #fdf3e7; }
        .qg-key { display: flex; transition: opacity 0.25s; }
        .qg-key.taken { opacity: 0.15; }
        .qg-agent { --pos: 2; --cell: calc((100% - 30px) / 6);
                    position: absolute; top: 50%; width: 24px; height: 24px; border-radius: 50%;
                    left: calc(var(--pos) * (var(--cell) + 6px) + var(--cell) / 2);
                    background: radial-gradient(circle at 38% 35%, #8ea6ff, #6b8afd 60%, #5670d8);
                    box-shadow: 0 2px 8px #0004; transform: translate(-50%, -50%);
                    transition: left 0.25s ease, transform 0.3s ease, opacity 0.3s ease; }
        .qg-agent.fell { transform: translate(-50%, -50%) scale(0.2); opacity: 0; }
        .qg-agent.escaped { transform: translate(-50%, -50%) scale(0.6); opacity: 0; }
        .qg-carry { position: absolute; right: -12px; top: -9px; display: flex; opacity: 0;
                    transition: opacity 0.2s; }
        .qg-agent.has-key .qg-carry { opacity: 1; }

        .qg-status { font-size: 14px; font-variant-numeric: tabular-nums; min-height: 1.4em; }
        .qg-bar { display: flex; gap: 6px; flex-wrap: wrap; }
        .qg button { font: inherit; font-size: 13px; padding: 5px 10px; border-radius: 8px;
                     border: 1px solid #8886; background: transparent; color: inherit; cursor: pointer; }
        .qg button:hover { background: #8882; }
        .qg .qg-primary { background: #5670d8; border-color: #5670d8; color: #fff; min-width: 84px; }
        .qg .qg-primary:hover { background: #4a62c4; }
        .qg-sliders { display: flex; gap: 6px 20px; flex-wrap: wrap; font-size: 13px; }
        .qg-sliders label { display: flex; align-items: center; gap: 6px; }
        .qg-sliders input { width: 90px; margin: 0; accent-color: #5670d8; }
        .qg-sliders output { min-width: 3ch; font-variant-numeric: tabular-nums; font-weight: 600; }

        .qg-chart-head { font-size: 12px; opacity: 0.75; margin-top: 2px; }
        .qg-chart-head span { opacity: 0.7; }
        .qg-svg { width: 280px; max-width: 100%; height: auto; display: block; overflow: visible; }
        .qg-svg .grid { stroke: currentColor; stroke-opacity: 0.1; }
        .qg-svg .zero { stroke: currentColor; stroke-opacity: 0.4; }
        .qg-svg .best { stroke: #16a34a; stroke-dasharray: 4 3; stroke-opacity: 0.8; }
        .qg-svg .line { fill: none; stroke: currentColor; stroke-opacity: 0.25; stroke-width: 1.5; }
        .qg-svg .tick { fill: currentColor; font-size: 10px; text-anchor: end;
                        dominant-baseline: middle; opacity: 0.55; }
        .qg-svg .count { fill: currentColor; font-size: 10px; opacity: 0.55; }

        .qg-q { flex: 0 0 auto; border-collapse: separate; border-spacing: 6px 4px;
                font-variant-numeric: tabular-nums; margin: -4px -6px; }
        .qg-q thead th { font-size: 13px; font-weight: 500; opacity: 0.65; padding: 0 4px 2px; }
        .qg-q tbody th, .qg-q td { border: 1px solid #8884; border-radius: 8px; }
        .qg-q tbody th { padding: 4px 10px; background: #8881; font-weight: 400; }
        .qg-q tbody th > div { display: flex; align-items: center; gap: 8px; }
        .qg-badge { width: 24px; height: 24px; border-radius: 6px; border: 1px solid #8886;
                    display: flex; align-items: center; justify-content: center;
                    font-size: 14px; font-weight: 600; }
        .qg-q td { min-width: 58px; padding: 4px 10px; text-align: center; font-size: 15px;
                   transition: background 0.3s; }
        .qg-q td.best { font-weight: 700; }
        .qg-q tr.current th { box-shadow: 0 0 0 2px #6b8afd; border-color: transparent; }
        .qg-q td.flash { animation: qg-flash 0.9s ease-out; }
        @keyframes qg-flash { from { box-shadow: 0 0 0 3px #e0b020; } to { box-shadow: 0 0 0 3px transparent; } }
        .qg-q tr.gap td { border: none; padding: 0; height: 4px; }
        """

    return (QLearningGame,)


@app.cell(hide_code=True)
def _(anywidget, traitlets):
    class Corridor(anywidget.AnyWidget):
        """The corridor game, played entirely in the browser. It reports the
        agent's state (cell and key) back to Python on every move.

        With `rewards=True` it also scores each step, counts episodes, ends an
        episode after `max_steps` steps and plots the total reward per episode.
        """

        cell = traitlets.Int(2).tag(sync=True)
        has_key = traitlets.Bool(False).tag(sync=True)
        rewards = traitlets.Bool(False).tag(sync=True)
        max_steps = traitlets.Int(0).tag(sync=True)  # 0 = no limit
        episode_rewards = traitlets.List(traitlets.Float()).tag(sync=True)

        _esm = """
        const N = 6, START = 2;
        const PIT = 0, KEY = 1, DOORS = N - 1;
        const STEP_R = -1, PIT_R = -10, DOORS_R = 10;
        const BEST = 6;  // key (−1), three steps back (3 × −1), doors (+10)
        const COLORS = { escaped: "#16a34a", pit: "#dc2626", timeout: "#8a8f99" };
        const fmtR = (r) => (r > 0 ? `+${r}` : r < 0 ? `−${-r}` : "0");

        // Bar chart of the total reward of each finished episode.
        function chartSvg(history) {
          const W = 600, H = 190, L = 34, R = 92, T = 12, B = 26;
          const lo = -30, hi = 10;
          const y = (v) => T + ((hi - v) / (hi - lo)) * (H - T - B);
          const slots = Math.max(10, history.length);
          const slot = (W - L - R) / slots;
          const bw = Math.max(2, Math.min(28, slot * 0.7));
          const x = (i) => L + slot * (i + 0.5);
          const grid = [-30, -20, -10, 0, 10].map((v) => `
            <line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="${v === 0 ? "zero" : "grid"}"/>
            <text x="${L - 6}" y="${y(v)}" class="ytick">${fmtR(v)}</text>`).join("");
          const bars = history.map(({ reward, outcome }, i) => {
            const top = y(Math.max(reward, 0)), h = Math.max(1, Math.abs(y(reward) - y(0)));
            const label = history.length <= 15
              ? `<text x="${x(i)}" y="${reward >= 0 ? top - 4 : top + h + 12}" class="val">${fmtR(reward)}</text>` : "";
            return `<g><title>Episode ${i + 1}: ${fmtR(reward)} (${outcome})</title>
              <rect x="${x(i) - bw / 2}" y="${top}" width="${bw}" height="${h}" rx="2" fill="${COLORS[outcome]}"/>${label}</g>`;
          }).join("");
          const every = Math.ceil(slots / 10);
          const xticks = history.map((_, i) => i).filter((i) => (i + 1) % every === 0 || i === 0)
            .map((i) => `<text x="${x(i)}" y="${H - B + 16}" class="xtick">${i + 1}</text>`).join("");
          const empty = history.length ? "" :
            `<text x="${(L + W - R) / 2}" y="${y(-10)}" class="empty">Finish an episode to see its reward here</text>`;
          return `
            <svg viewBox="0 0 ${W} ${H}" class="cg-chart" role="img" aria-label="Total reward per episode">
              ${grid}
              <line x1="${L}" x2="${W - R}" y1="${y(BEST)}" y2="${y(BEST)}" class="best"/>
              <text x="${W - R + 6}" y="${y(BEST)}" class="bestlabel">best: +${BEST}</text>
              ${bars}${xticks}${empty}
              <text x="${W - R}" y="${H - 2}" class="xlabel">episode</text>
            </svg>`;
        }

        const doorSvg = `
          <svg viewBox="0 0 40 52" class="cg-door" aria-hidden="true">
            <rect x="3" y="3" width="34" height="47" rx="2" class="frame"/>
            <g class="leaf">
              <rect x="6" y="6" width="28" height="44" rx="1"/>
              <rect x="10" y="10" width="20" height="15" rx="1" class="panel"/>
              <rect x="10" y="29" width="20" height="17" rx="1" class="panel"/>
              <circle cx="29" cy="28" r="1.8" class="knob"/>
            </g>
          </svg>`;

        const keySvg = `
          <svg viewBox="0 0 48 24" class="cg-key" aria-hidden="true">
            <circle cx="10" cy="12" r="7.5" fill="none" stroke-width="4"/>
            <path d="M17 12h27M36 12v7M42 12v5" fill="none" stroke-width="4" stroke-linecap="round"/>
          </svg>`;

        function render({ model, el }) {
          const scored = model.get("rewards");
          const maxSteps = model.get("max_steps");
          el.innerHTML = `
            <div class="cg ${scored ? "scored" : ""}" tabindex="0" aria-label="Corridor game. Use the left and right arrow keys to move.">
              <div class="cg-track">
                ${Array.from({ length: N }, (_, i) => `
                  <div class="cg-cell ${i === PIT ? "pit" : ""} ${i === KEY ? "key" : ""} ${i === DOORS ? "doors" : ""}">
                    <span class="cg-idx">${i}</span>
                    ${i === PIT ? `<span class="cg-label">pit${scored ? `<br>${fmtR(PIT_R)}` : ""}</span>` : ""}
                    ${i === KEY ? `${keySvg}<span class="cg-label">key</span>` : ""}
                    ${i === DOORS ? `${doorSvg}<span class="cg-label"><span class="cg-lock">🔒 </span>doors${scored ? `<br>+${DOORS_R}` : ""}</span>` : ""}
                  </div>`).join("")}
                <div class="cg-agent"><span class="cg-carry">${keySvg}</span></div>
              </div>
              <div class="cg-bar">
                <button data-a="left">← Left</button>
                <button data-a="right">Right →</button>
                <span class="cg-status"></span>
                <button data-a="reset" class="cg-reset">↺ Restart</button>
              </div>
              ${scored ? `
                <div class="cg-plot">
                  <div class="cg-plot-head">
                    <span>Total reward per episode</span>
                    <span class="cg-legend">
                      <i style="background:${COLORS.escaped}"></i>escaped
                      <i style="background:${COLORS.pit}"></i>pit
                      <i style="background:${COLORS.timeout}"></i>out of steps
                    </span>
                    <button data-a="clear">Clear</button>
                  </div>
                  <div class="cg-plot-body"></div>
                </div>` : ""}
            </div>`;

          const root = el.querySelector(".cg");
          const agent = el.querySelector(".cg-agent");
          const status = el.querySelector(".cg-status");
          const doorsCell = el.querySelector(".cg-cell.doors");
          const keyCell = el.querySelector(".cg-cell.key");
          const btn = (a) => el.querySelector(`[data-a="${a}"]`);
          const track = el.querySelector(".cg-track");
          const plot = el.querySelector(".cg-plot-body");

          let pos, steps, done, hasKey, bumped, total, outcome;
          let history = [];  // [{ reward, outcome }] for finished episodes

          function drawChart() {
            if (plot) plot.innerHTML = chartSvg(history);
          }

          // A "−1" / "+10" that floats up from the agent after each step.
          function pop(r) {
            const p = document.createElement("div");
            p.className = `cg-pop ${r > 0 ? "pos" : "neg"}`;
            p.textContent = fmtR(r);
            p.style.setProperty("--pos", pos);
            track.appendChild(p);
            p.addEventListener("animationend", () => p.remove());
          }

          function draw() {
            model.set("cell", pos);
            model.set("has_key", hasKey);
            model.save_changes();
            agent.style.setProperty("--pos", pos);
            agent.classList.toggle("fell", done && pos === PIT);
            agent.classList.toggle("escaped", done && pos === DOORS);
            agent.classList.toggle("has-key", hasKey);
            keyCell.classList.toggle("taken", hasKey);
            doorsCell.classList.toggle("unlocked", hasKey);
            doorsCell.querySelector(".cg-door").classList.toggle("open", done && pos === DOORS);
            btn("left").disabled = btn("right").disabled = done;
            const s = `${steps} step${steps === 1 ? "" : "s"}`;
            if (scored) {
              const ep = `Episode ${history.length + (done ? 0 : 1)}`;
              btn("reset").textContent = done ? "Next episode →" : "↺ Restart episode";
              if (!done) {
                const hint = bumped ? " · Locked!" : "";
                status.textContent = `${ep} · step ${steps}/${maxSteps || "∞"} · reward ${fmtR(total)}${hint}`;
                status.className = "cg-status";
              } else {
                const what = { escaped: "Escaped", pit: "Fell into the pit", timeout: "Out of steps" }[outcome];
                status.textContent = `${ep}: ${what} after ${s}. Total reward ${fmtR(total)}`;
                status.className = `cg-status ${outcome === "escaped" ? "win" : "lose"}`;
              }
              return;
            }
            if (!done) {
              status.textContent = bumped
                ? `${s} · The doors are locked. Find the key first.`
                : hasKey
                ? `${s} · You have the key. Now get to the doors.`
                : `${s} · Use ← → or the buttons.`;
              status.className = "cg-status";
            } else if (pos === PIT) {
              status.textContent = `You fell into the pit after ${s}.`;
              status.className = "cg-status lose";
            } else {
              status.textContent = `You escaped after ${s}!`;
              status.className = "cg-status win";
            }
          }

          function reset() {
            pos = START; steps = 0; done = false; hasKey = false; bumped = false;
            total = 0; outcome = null;
            draw();
          }

          function move(dir) {
            if (done) return;
            let next = Math.min(N - 1, Math.max(0, pos + dir));
            steps += 1;
            // Without the key the doors act as a wall: you bump and stay put.
            bumped = next === DOORS && !hasKey;
            if (bumped) {
              next = pos;
              agent.classList.remove("bump");
              void agent.offsetWidth; // restart the animation
              agent.classList.add("bump");
            }
            pos = next;
            if (pos === KEY) hasKey = true;
            done = pos === PIT || pos === DOORS;
            // −10 / +10 when the episode ends in the pit / at the doors,
            // −1 for any other step (bumping into locked doors included).
            const r = pos === PIT ? PIT_R : pos === DOORS ? DOORS_R : STEP_R;
            if (scored) {
              total += r;
              pop(r);
              outcome = pos === PIT ? "pit" : pos === DOORS ? "escaped" : null;
              if (!done && maxSteps && steps >= maxSteps) { done = true; outcome = "timeout"; }
              if (done) {
                history.push({ reward: total, outcome });
                model.set("episode_rewards", history.map((h) => h.reward));
                drawChart();
              }
            }
            draw();
          }

          btn("left").addEventListener("click", () => move(-1));
          btn("right").addEventListener("click", () => move(1));
          btn("reset").addEventListener("click", () => { reset(); root.focus(); });
          if (plot) {
            btn("clear").addEventListener("click", () => {
              history = [];
              model.set("episode_rewards", []);
              drawChart();
              reset();
              root.focus();
            });
          }
          root.addEventListener("keydown", (e) => {
            if (e.key === "ArrowLeft") move(-1);
            else if (e.key === "ArrowRight") move(1);
            else if (e.key === "r" || e.key === "R" || (done && (e.key === "Enter" || e.key === " "))) reset();
            else return;
            e.preventDefault();
          });

          reset();
          drawChart();
        }
        export default { render };
        """

        _css = """
        .cg { --gap: 8px; display: flex; flex-direction: column; gap: 12px;
              max-width: 540px; margin: 0 auto;
              font-family: system-ui, sans-serif; outline: none; }
        .cg-track { position: relative; display: grid;
                    grid-template-columns: repeat(6, 1fr); gap: var(--gap); }
        .cg-cell { position: relative; aspect-ratio: 1; border-radius: 12px;
                   border: 1px solid #8884; background: #8881;
                   display: flex; flex-direction: column; align-items: center;
                   justify-content: center; gap: 4px; }
        .cg-idx { position: absolute; top: 6px; left: 9px; font-size: 13px; opacity: 0.6; }
        .cg-label { font-size: 14px; line-height: 1.25; text-align: center; }
        .cg-cell.pit { background: #3b3f4a; border-color: transparent; color: #f1f1f4; }
        .cg-cell.doors { background: #8a5a33; border-color: transparent; color: #fdf3e7; }
        .cg-cell.pit .cg-idx, .cg-cell.doors .cg-idx { opacity: 0.9; }

        .cg-key { width: 46%; height: auto; stroke: #e0b020; }
        .cg-cell.key .cg-key, .cg-cell.key .cg-label { transition: opacity 0.25s; }
        .cg-cell.key.taken .cg-key, .cg-cell.key.taken .cg-label { opacity: 0.15; }
        .cg-cell.doors.unlocked .cg-lock { display: none; }

        .cg-door { width: 34%; height: auto; }
        .cg-door .frame { fill: #2a1a0e; }
        .cg-door .leaf { fill: #c48a52; transform-origin: 6px 50%;
                         transition: transform 0.5s ease; }
        .cg-door .panel { fill: none; stroke: #8a5a33; stroke-width: 1.5; }
        .cg-door .knob { fill: #f2c94c; }
        .cg-door.open .frame { fill: #fff4c7; }
        .cg-door.open .leaf { transform: perspective(60px) rotateY(-65deg); }

        /* The agent sits on top of the grid and slides between cells. */
        .cg-agent { --pos: 2; --cell: calc((100% - 5 * var(--gap)) / 6);
                    position: absolute; top: 50%; width: calc(var(--cell) * 0.45);
                    aspect-ratio: 1; border-radius: 50%; pointer-events: none;
                    left: calc(var(--pos) * (var(--cell) + var(--gap)) + var(--cell) / 2);
                    background: radial-gradient(circle at 38% 35%, #8ea6ff, #6b8afd 60%, #5670d8);
                    box-shadow: 0 3px 10px #0004;
                    transform: translate(-50%, -50%);
                    transition: left 0.25s ease, transform 0.4s ease, opacity 0.4s ease; }
        .cg-agent.fell { transform: translate(-50%, -50%) scale(0.2); opacity: 0; }
        .cg-agent.escaped { transform: translate(-50%, -50%) scale(0.6); opacity: 0; }
        .cg-agent.bump { animation: cg-bump 0.3s ease; }
        @keyframes cg-bump { 0%, 100% { translate: 0; } 40% { translate: 18%; } }

        /* The key the agent carries once it has picked it up. */
        .cg-carry { position: absolute; right: -35%; top: -25%; width: 75%;
                    opacity: 0; transform: scale(0.4); transition: 0.25s ease; }
        .cg-carry .cg-key { width: 100%; filter: drop-shadow(0 1px 2px #0006); }
        .cg-agent.has-key .cg-carry { opacity: 1; transform: none; }

        .cg-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
        .cg-bar button { font: inherit; font-size: 14px; padding: 6px 12px;
                         border-radius: 8px; border: 1px solid #8886;
                         background: transparent; color: inherit; cursor: pointer; }
        .cg-bar button:hover:not(:disabled) { background: #8882; }
        .cg-bar button:disabled { opacity: 0.4; cursor: default; }
        .cg-status { flex: 1; font-size: 14px; opacity: 0.8; padding-left: 6px;
                     font-variant-numeric: tabular-nums; }
        .cg-status.win { color: #16a34a; opacity: 1; font-weight: 600; }
        .cg-status.lose { color: #dc2626; opacity: 1; font-weight: 600; }

        /* Reward pop-ups that float up from the agent. */
        .cg-pop { --cell: calc((100% - 5 * var(--gap)) / 6);
                  position: absolute; top: 18%; pointer-events: none;
                  left: calc(var(--pos) * (var(--cell) + var(--gap)) + var(--cell) / 2);
                  transform: translateX(-50%); font-weight: 700; font-size: 16px;
                  animation: cg-pop 0.9s ease-out forwards; }
        .cg-pop.neg { color: #dc2626; }
        .cg-pop.pos { color: #16a34a; }
        @keyframes cg-pop { from { opacity: 1; translate: 0 0; }
                            to { opacity: 0; translate: 0 -28px; } }

        /* Reward-per-episode chart. */
        .cg-plot { border-top: 1px solid #8883; padding-top: 12px; }
        .cg-plot-head { display: flex; align-items: center; gap: 14px; flex-wrap: wrap;
                        font-size: 14px; font-weight: 600; }
        .cg-legend { flex: 1; display: flex; align-items: center; gap: 6px;
                     font-weight: 400; font-size: 13px; opacity: 0.75; }
        .cg-legend i { width: 10px; height: 10px; border-radius: 2px; margin-left: 8px; }
        .cg-plot-head button { font: inherit; font-size: 13px; font-weight: 400;
                               padding: 4px 10px; border-radius: 8px;
                               border: 1px solid #8886; background: transparent;
                               color: inherit; cursor: pointer; }
        .cg-plot-head button:hover { background: #8882; }
        .cg-chart { width: 100%; height: auto; display: block; margin-top: 6px;
                    font-family: system-ui, sans-serif; overflow: visible; }
        .cg-chart .grid { stroke: currentColor; stroke-opacity: 0.1; }
        .cg-chart .zero { stroke: currentColor; stroke-opacity: 0.5; }
        .cg-chart .best { stroke: #16a34a; stroke-dasharray: 5 4; stroke-opacity: 0.8; }
        .cg-chart text { fill: currentColor; font-size: 12px; }
        .cg-chart .ytick { text-anchor: end; dominant-baseline: middle; opacity: 0.6; }
        .cg-chart .xtick { text-anchor: middle; opacity: 0.6; }
        .cg-chart .xlabel { text-anchor: end; opacity: 0.6; }
        .cg-chart .val { text-anchor: middle; font-size: 11px; opacity: 0.85; }
        .cg-chart .bestlabel { fill: #16a34a; dominant-baseline: middle; }
        .cg-chart .empty { text-anchor: middle; opacity: 0.5; font-size: 14px; }
        """

    return (Corridor,)


@app.cell(hide_code=True)
def _(Corridor, mo):
    corridor = mo.ui.anywidget(Corridor())
    corridor
    return (corridor,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This game is trivial for us, but it makes a good first example of an _agent_. But what is an agent?

    **Agent** is the thing that makes decisions and learns. In our example, it's going to be the blue ball (the "player"). We won't hard-code any rules for the agent to follow. Instead, it will learn on its own which moves pay off, by interacting with the environment.

    **Environment** is everything the agent doesn't control: the corridor, the pit, the key, the doors, and the rules about what happens when you step somewhere. The agent acts, and the environment responds.

    **State** is a description of the situation the agent is in right now, containing what the agent needs to decide what to do. In our game, it's two facts:

    - Which cell it's standing on
    - Whether it holds the key
    """)
    return


@app.cell(hide_code=True)
def _(corridor, mo):
    def state_view(cell, has_key):
        """What the agent sees: its cell number and whether it holds the key."""
        key_style = (
            'stroke="#e0b020" stroke-width="4"'
            if has_key
            else 'stroke="currentColor" stroke-opacity="0.45" stroke-width="2.5" stroke-dasharray="4 3"'
        )
        key = f"""
          <svg viewBox="0 0 48 24" width="64" aria-hidden="true" fill="none" {key_style}>
            <circle cx="10" cy="12" r="7.5"/>
            <path d="M17 12h27M36 12v7M42 12v5" stroke-linecap="round"/>
          </svg>"""
        return mo.Html(f"""
        <div class="sv" role="img"
             aria-label="Agent state: cell {cell}, {'has' if has_key else 'no'} key">
          <div class="sv-item">
            <div class="sv-ball"></div>
            <span>agent</span>
          </div>
          <div class="sv-sees">sees</div>
          <div class="sv-item">
            <div class="sv-cell">{cell}</div>
            <span>cell</span>
          </div>
          <div class="sv-item">
            <div class="sv-key">{key}</div>
            <span>{"has key" if has_key else "no key"}</span>
          </div>
        </div>
        <style>
          .sv {{ display: flex; align-items: center; justify-content: center;
                 gap: 28px; padding: 18px 24px; margin: 4px auto;
                 width: fit-content; border: 1px solid #8884; border-radius: 14px;
                 background: #8881; font-family: system-ui, sans-serif; }}
          .sv-item {{ display: flex; flex-direction: column; align-items: center;
                      gap: 8px; font-size: 13px; opacity: 0.9; }}
          .sv-item > span {{ opacity: 0.7; }}
          .sv-sees {{ font-size: 13px; opacity: 0.5; }}
          .sv-ball {{ width: 40px; height: 40px; margin: 12px 0; border-radius: 50%;
                      background: radial-gradient(circle at 38% 35%, #8ea6ff, #6b8afd 60%, #5670d8);
                      box-shadow: 0 3px 10px #0004; }}
          .sv-cell {{ width: 64px; height: 64px; border-radius: 12px;
                      border: 1px solid #8886; display: flex; align-items: center;
                      justify-content: center; font-size: 28px; font-weight: 600;
                      font-variant-numeric: tabular-nums; }}
          .sv-key {{ height: 64px; display: flex; align-items: center; }}
        </style>
        """)

    state_view(corridor.value["cell"], corridor.value["has_key"])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    But if the agent only sees these two things, how is it supposed to know that the goal is to find a key and unlock the doors to escape? That's where rewards come in.

    **Reward** is a number the environment hands back after each step, telling the agent how that step went. In our game it's +10 for escaping through the doors, −10 for falling into the pit, and −1 for every other step (so wasting time costs something). Picking up the key gives nothing by itself; it only matters because it lets you escape later. The agent is never told _what_ to do, only given scores.

    **Action** is one of the moves the agent can make in a state. Here there are only two: step left or step right.

    /// warning | Choosing rewards
    Rewards are easy to get wrong: if you forget the step cost, an agent has no reason to hurry (unless rewards that come later count for less, which we'll get to in the Bellman section).
    ///

    **Episode** is one completed attempt, from the starting position to an ending. An episode in our game ends when the agent falls in the pit, escapes through the doors, or runs out of steps. An episode is also how we measure progress: plot the total reward per episode and we can watch the agent improve.

    The total reward the agent collects from some point until the episode ends is called the **return**. A single reward tells you how one step went; the return tells you how everything from here on went.
    """)
    return


@app.cell(hide_code=True)
def _(Corridor, mo):
    scored_corridor = mo.ui.anywidget(Corridor(rewards=True, max_steps=20))
    scored_corridor
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Now we get to the more interesting part: how do we make the agent learn?

    ## Q-Value

    Let's say you're the agent. You're at cell 2 without the key. If you go right, and then play perfectly from there, what total reward do you get?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    q_guess = mo.ui.text(placeholder="e.g. 7", label="Total reward:").form(
        submit_button_label="Check", clear_on_submit=False
    )
    q_guess
    return (q_guess,)


@app.cell(hide_code=True)
def _(mo, q_guess):
    def check_q_guess(raw):
        """Feedback on the reader's answer to the cell-2-going-right question."""
        if raw is None:
            return None
        text = raw.strip().replace("−", "-").replace("+", "")
        try:
            guess = float(text)
        except ValueError:
            return mo.callout(mo.md(f"`{raw}` isn't a number. Try something like `7` or `-3`."), kind="warn")

        solution = mo.md(r"""
        /// details | Show the solution
        | step | move | lands on | reward |
        |---|---|---|---|
        | 1 | → | cell 3, no key | −1 |
        | 2 | ← | cell 2, no key | −1 |
        | 3 | ← | cell 1, **picks up the key** | −1 |
        | 4 | → | cell 2 | −1 |
        | 5 | → | cell 3 | −1 |
        | 6 | → | cell 4 | −1 |
        | 7 | → | doors | +10 |

        Total: 6 × (−1) + 10 = **+4**.
        ///
        """)
        if guess == 4:
            return mo.callout(mo.md(
                "**Correct: +4.** Going → wastes a step, because you still need the key on "
                "the left. You pay for that step and then for the walk back: six steps of −1, then +10 "
                "at the doors."
            ), kind="success")
        hints = {
            6: "That's what you get for going **←** first. The question asks about going **→**: "
               "where does that leave you, and do you have the key yet?",
            8: "That would be right **if you already had the key**. You don't, so the doors are still locked.",
            10: "Don't forget that every step that doesn't end the episode costs −1.",
            7: "Close, but count the steps again. Going → first means you have to come back.",
        }
        hint = hints.get(guess, "Trace it step by step: where does → take you, and can you open the doors yet?")
        return mo.vstack([
            mo.callout(mo.md(f"**Not quite.** {hint}"), kind="warn"),
            solution,
        ])

    check_q_guess(q_guess.value)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This total is the return you get for going right from cell 2 without the key, and it's called the **Q-value** of that state and action.

    **Q-value** $Q(s,a)$ is the expected return from taking action $a$ in state $s$, then playing optimally afterwards. "Expected" matters in games with randomness, where the same move can turn out differently each time, so we average over the outcomes. Our game has no randomness, so the Q-value is simply the return: $Q(\text{cell 2, no key}, \rightarrow) = 4$.

    If we had chosen to go left instead, the Q-value would be 6.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    def q_table_view(rows, compact=False, decimals=2):
        """A Q-table: one row per state, one column per action.
        `rows` holds (cell, has_key, (q_left, q_right), notes) tuples, where
        `notes` are optional small captions under each value. The better
        action of each row is in bold; values are rounded to `decimals`,
        and a rounded tie has no winner."""
        def color(v):
            a = min(1, abs(v) / 10) * 0.45
            return f"rgba(22,163,74,{a})" if v > 0 else f"rgba(220,38,38,{a})" if v < 0 else "transparent"

        def fmt(v):
            v = round(v, decimals)
            return "0" if v == 0 else ("−" if v < 0 else "") + f"{abs(v):g}"

        def key_icon(has_key):
            style = (
                'stroke="#e0b020" stroke-width="4"'
                if has_key
                else 'stroke="currentColor" stroke-opacity="0.45" stroke-width="2.5" stroke-dasharray="4 3"'
            )
            return f"""<svg viewBox="0 0 48 24" width="34" aria-hidden="true" fill="none" {style}>
              <circle cx="10" cy="12" r="7.5"/>
              <path d="M17 12h27M36 12v7M42 12v5" stroke-linecap="round"/></svg>"""

        def row_html(cell, has_key, values, notes=("", "")):
            rounded = [round(v, decimals) for v in values]
            best = max(range(2), key=lambda a: rounded[a]) if rounded[0] != rounded[1] else None
            tds = "".join(f"""
              <td class="qr-v {'best' if a == best else ''}" style="background:{color(v)}">
                <div class="qr-num">{fmt(v)}</div>
                {f'<div class="qr-note">{notes[a]}</div>' if notes[a] else ''}
              </td>""" for a, v in enumerate(values))
            return f"""
            <tr>
              <th class="qr-state"><div>
                <span class="qr-cell">{cell}</span>{key_icon(has_key)}
                <span class="qr-dim">{'key' if has_key else 'no key'}</span>
              </div></th>{tds}
            </tr>"""

        # A thin spacer row wherever the key status changes, to group the states.
        gap = '<tr class="qr-gap" aria-hidden="true"><td colspan="3"></td></tr>'
        body = "".join(
            (gap if i and r[1] != rows[i - 1][1] else "") + row_html(*r)
            for i, r in enumerate(rows)
        )
        return mo.Html(f"""
        <table class="qr {'compact' if compact else ''}" aria-label="Q-table">
          <thead><tr><th>state</th><th>← left</th><th>→ right</th></tr></thead>
          <tbody>{body}</tbody>
        </table>
        <style>
          .qr {{ margin: 8px auto; border-collapse: separate; border-spacing: 8px;
                 font-family: system-ui, sans-serif; font-variant-numeric: tabular-nums; }}
          .qr thead th {{ font-size: 13px; font-weight: 500; opacity: 0.65; padding: 0 4px; }}
          .qr td, .qr tbody th {{ border: 1px solid #8884; border-radius: 12px; }}
          .qr-state {{ padding: 12px 16px; background: #8881; font-weight: 400; }}
          .qr-state > div {{ display: flex; align-items: center; gap: 12px; }}
          .qr-cell {{ width: 40px; height: 40px; border-radius: 10px; border: 1px solid #8886;
                      display: flex; align-items: center; justify-content: center;
                      font-size: 20px; font-weight: 600; }}
          .qr-dim {{ font-size: 13px; opacity: 0.65; min-width: 5ch; }}
          .qr-v {{ min-width: 96px; padding: 10px 16px; text-align: center; }}
          .qr-num {{ font-size: 24px; }}
          .qr-v.best .qr-num {{ font-weight: 700; }}
          .qr-note {{ font-size: 12px; opacity: 0.7; margin-top: 2px; }}

          .qr.compact {{ border-spacing: 6px 4px; }}
          .qr.compact .qr-state {{ padding: 6px 12px; }}
          .qr.compact .qr-cell {{ width: 30px; height: 30px; font-size: 16px; border-radius: 8px; }}
          .qr.compact .qr-v {{ min-width: 80px; padding: 6px 14px; }}
          .qr.compact .qr-num {{ font-size: 18px; }}
          .qr tr.qr-gap td {{ border: none; padding: 0; height: 6px; }}
        </style>
        """)

    def q_row_view(cell, has_key, values, notes=("", "")):
        """A single row of a Q-table."""
        return q_table_view([(cell, has_key, values, notes)])

    return q_row_view, q_table_view


@app.cell(hide_code=True)
def _():
    def corridor_step(cell, has_key, action):
        """The corridor's rules: action 0 is ←, 1 is →.
        Returns (next cell, has key, reward, episode over)."""
        nxt = min(5, max(0, cell + (1 if action else -1)))
        if nxt == 5 and not has_key:  # the locked doors act as a wall
            nxt = cell
        has_key = has_key or nxt == 1
        reward = -10 if nxt == 0 else 10 if nxt == 5 else -1
        return nxt, has_key, reward, nxt in (0, 5)

    def optimal_q(gamma=1.0, sweeps=100):
        """The true Q-table, found by repeatedly applying the Bellman equation
        until no value changes. q[key][cell][action]."""
        q = [[[0.0, 0.0] for _ in range(6)] for _ in range(2)]
        for _ in range(sweeps):
            for key in (0, 1):
                for cell in range(1, 5):
                    for action in (0, 1):
                        nxt, nkey, r, done = corridor_step(cell, bool(key), action)
                        future = 0.0 if done else max(q[int(nkey)][nxt])
                        q[key][cell][action] = r + gamma * future
        return q

    true_q = optimal_q()
    return optimal_q, true_q


@app.cell(hide_code=True)
def _(q_row_view, true_q):
    q_row_view(
        2, False, true_q[0][2],
        notes=("grab the key first", "your answer"),
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    These Q-values will help us decide which action to take to get the highest return.

    ## Q-Table

    We store these Q-values per state and action in a **Q-table**. Here is the already filled out Q-table for our simple game (we'll see how an agent can learn these values on its own in a moment):
    """)
    return


@app.cell(hide_code=True)
def _(q_table_view, true_q):
    # Every state the agent can stand in: cells 2–4 without the key (you pick
    # it up the moment you reach cell 1), cells 1–4 with it. The pit and the
    # doors end the episode, so there's nothing left to decide there.
    q_table_view(
        [(c, False, true_q[0][c]) for c in (2, 3, 4)]
        + [(c, True, true_q[1][c]) for c in (1, 2, 3, 4)],
        compact=True,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    To act, you just pick the action with the higher Q-value. Where should you move in the following states, and what return can you expect from there? (The return you can expect from a state, if you play well from there, is called the **value** of that state.)
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    # (cell, has key) for each question, and why the right move is right.
    lr_questions = [
        (4, False, "The doors are right there, but they're locked. Go back for the key."),
        (4, True, "Same cell, but now you hold the key, so the doors open."),
        (1, True, "Going left drops you into the pit."),
    ]

    def mini_corridor(cell, has_key):
        """A small picture of the corridor with the agent on `cell`."""
        key_svg = """<svg viewBox="0 0 48 24" width="{w}" aria-hidden="true" fill="none"
          stroke="#e0b020" stroke-width="4"><circle cx="10" cy="12" r="7.5"/>
          <path d="M17 12h27M36 12v7M42 12v5" stroke-linecap="round"/></svg>"""
        squares = []
        for i in range(6):
            kind = "pit" if i == 0 else "doors" if i == 5 else ""
            inner = ""
            if i == 1 and not has_key:
                inner = key_svg.format(w=18)
            if i == cell:
                carry = f'<span class="mc-carry">{key_svg.format(w=14)}</span>' if has_key else ""
                inner = f'<span class="mc-agent">{carry}</span>'
            squares.append(f'<div class="mc-sq {kind}">{inner}</div>')
        label = f"cell {cell}, {'with' if has_key else 'no'} key"
        return f'<div class="mc" role="img" aria-label="{label}">{"".join(squares)}</div>'

    _css = """
    <style>
      .lr { display: flex; flex-direction: column; gap: 12px; }
      .lr-row { display: flex; align-items: center; gap: 20px; flex-wrap: wrap; }
      .mc { display: inline-grid; grid-template-columns: repeat(6, 26px); gap: 3px; }
      .mc-sq { position: relative; width: 26px; height: 26px; border-radius: 6px;
               border: 1px solid #8884; background: #8881; display: flex;
               align-items: center; justify-content: center; }
      .mc-sq.pit { background: #3b3f4a; border-color: transparent; }
      .mc-sq.doors { background: #8a5a33; border-color: transparent; }
      .mc-agent { position: relative; width: 14px; height: 14px; border-radius: 50%;
                  background: radial-gradient(circle at 38% 35%, #8ea6ff, #6b8afd 60%, #5670d8);
                  box-shadow: 0 1px 4px #0004; }
      .mc-carry { position: absolute; right: -11px; top: -8px; display: flex; }
      .lr-n { font-size: 14px; opacity: 0.6; font-variant-numeric: tabular-nums; }
      .lr-fb { display: flex; flex-direction: column; gap: 10px; }
      .lr-fb-n { font-size: 14px; font-weight: 600; opacity: 0.7; }
      .lr-ok, .lr-off { font-size: 14px; }
      .lr-ok { color: #16a34a; }
      .lr-off { color: #d97706; }
    </style>"""
    # `batch` fills the {placeholders} with str.format, so escape the CSS braces.
    _template = (
        '<div class="lr">'
        + "".join(
            f'<div class="lr-row"><span class="lr-n">{i + 1}.</span>'
            f"{mini_corridor(cell, has_key)}{{move_{i}}}{{reward_{i}}}</div>"
            for i, (cell, has_key, _why) in enumerate(lr_questions)
        )
        + "</div>"
        + _css.replace("{", "{{").replace("}", "}}")
    )
    _fields = {}
    for _i in range(len(lr_questions)):
        _fields[f"move_{_i}"] = mo.ui.radio(options=["← left", "→ right"], inline=True)
        _fields[f"reward_{_i}"] = mo.ui.text(placeholder="e.g. 3", label="expected return:")
    lr_form = (
        mo.Html(_template)
        .batch(**_fields)
        .form(submit_button_label="Check answers", clear_on_submit=False)
    )
    lr_form
    return lr_form, lr_questions


@app.cell(hide_code=True)
def _(lr_form, lr_questions, mo, true_q):
    def num(v):
        return ("−" if v < 0 else "") + f"{abs(v):g}"

    def move_feedback(cell, has_key, why, choice):
        left, right = true_q[int(has_key)][cell]
        best = "← left" if left > right else "→ right"
        vals = f"← {num(left)} vs → {num(right)}"
        if choice is None:
            return f'<div class="lr-off">✗ No move picked: {vals}, so go {best}. {why}</div>'
        if choice == best:
            return f'<div class="lr-ok">✓ Correct: {vals}. {why}</div>'
        return f'<div class="lr-off">✗ Not quite: {vals}, so go {best}. {why}</div>'

    def reward_feedback(cell, has_key, raw):
        left, right = true_q[int(has_key)][cell]
        best, other = max(left, right), min(left, right)
        if not raw.strip():
            return f'<div class="lr-off">✗ No return entered. The better move is worth {num(best)}.</div>'
        try:
            guess = float(raw.strip().replace("−", "-").replace("+", ""))
        except ValueError:
            return f'<div class="lr-off">✗ "{raw}" isn\'t a number. The better move is worth {num(best)}.</div>'
        if abs(guess - best) < 0.01:
            return f'<div class="lr-ok">✓ Correct: {num(best)}, the Q-value of the better move, which is the value of this state.</div>'
        if abs(guess - other) < 0.01:
            return (f'<div class="lr-off">✗ {num(other)} is what the worse move gets. '
                    f'Playing well means taking the better one: {num(best)}.</div>')
        return (f'<div class="lr-off">✗ Not quite: read it off the table. '
                f'The better move is worth {num(best)}.</div>')

    _answers = lr_form.value
    _out = None
    if _answers is not None:
        _out = mo.Html(
            '<div class="lr-fb">'
            + "".join(
                f'<div><div class="lr-fb-n">{i + 1}.</div>'
                + move_feedback(cell, has_key, why, _answers[f"move_{i}"])
                + reward_feedback(cell, has_key, _answers[f"reward_{i}"])
                + "</div>"
                for i, (cell, has_key, why) in enumerate(lr_questions)
            )
            + "</div>"
        )
    _out
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The Bellman Optimality Equation

    Let's say you're at cell 3 and already have the key. The Q-value of moving right is 9.

    $$
    Q(3,\text{key},\rightarrow) = 9 = \underbrace{-1}_{\text{reward}} + \underbrace{\max(8,\, 10)}_{\text{best value at cell 4}}
    $$
    """)
    return


@app.cell(hide_code=True)
def _(mo, true_q):
    def bellman_picture(q):
        """Q(3, key, →) built from the reward of the step and the best value
        at the cell it leads to, colour-coded like the equation below it."""
        q3, q4 = q[1][3], q[1][4]
        f = lambda v: ("−" if v < 0 else "") + f"{abs(v):g}"
        blue, orange, green = "#5670d8", "#d97706", "#16a34a"

        def card(x, cell, values, ring, ring_color):
            chips = "".join(f"""
              <g transform="translate({x + 104} {58 + a * 44})">
                <rect width="78" height="34" rx="8" fill="none" stroke-opacity="0.35"
                      stroke="currentColor" {f'stroke="{ring_color}" stroke-opacity="1" stroke-width="2.5"' if a == ring else ''}/>
                <text x="39" y="22.5" text-anchor="middle" font-size="16"
                      {f'font-weight="700" fill="{ring_color}"' if a == ring else 'fill="currentColor" opacity="0.6"'}>{'←→'[a]} {f(v)}</text>
              </g>""" for a, v in enumerate(values))
            return f"""
              <rect x="{x}" y="14" width="200" height="140" rx="14" fill="currentColor" fill-opacity="0.04"
                    stroke="currentColor" stroke-opacity="0.25"/>
              <text x="{x + 100}" y="38" text-anchor="middle" font-size="13" fill="currentColor" opacity="0.65">cell {cell} · with the key</text>
              <rect x="{x + 22}" y="66" width="62" height="62" rx="10" fill="none" stroke="currentColor" stroke-opacity="0.4"/>
              <circle cx="{x + 53}" cy="97" r="13" fill="#6b8afd"/>
              <g transform="translate({x + 58} 76) scale(0.42)" fill="none" stroke="#e0b020" stroke-width="5">
                <circle cx="10" cy="12" r="7.5"/><path d="M17 12h27M36 12v7M42 12v5" stroke-linecap="round"/>
              </g>
              {chips}"""

        return mo.Html(f"""
        <svg viewBox="0 0 640 262" style="width:100%;max-width:640px;display:block;margin:8px auto;font-family:system-ui,sans-serif"
             role="img" aria-label="Q(3, key, right) equals reward −1 plus the best value at cell 4, max(8, 10), which is 9">
          <defs><marker id="bp-head" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
            <path d="M0 0L10 5L0 10z" fill="{orange}"/></marker></defs>
          {card(30, 3, q3, 1, blue)}
          {card(410, 4, q4, max(range(2), key=lambda a: q4[a]), green)}
          <path d="M 238 92 C 290 62, 350 62, 402 92" fill="none" stroke="{orange}" stroke-width="2.5" marker-end="url(#bp-head)"/>
          <text x="320" y="54" text-anchor="middle" font-size="15" fill="{orange}" font-weight="600">→  reward −1</text>
          <text x="320" y="134" text-anchor="middle" font-size="12" fill="currentColor" opacity="0.55">then play as well</text>
          <text x="320" y="150" text-anchor="middle" font-size="12" fill="currentColor" opacity="0.55">as possible</text>
          <g font-size="24" text-anchor="middle" font-variant-numeric="tabular-nums">
            <text x="170" y="210" fill="{blue}" font-weight="700">{f(q3[1])}</text>
            <text x="225" y="210" fill="currentColor" opacity="0.6">=</text>
            <text x="285" y="210" fill="{orange}" font-weight="700">−1</text>
            <text x="345" y="210" fill="currentColor" opacity="0.6">+</text>
            <text x="450" y="210" fill="{green}" font-weight="700">max({f(q4[0])}, {f(q4[1])})</text>
          </g>
          <g font-size="12" text-anchor="middle" fill="currentColor" opacity="0.6">
            <text x="170" y="236">Q(3, key, →)</text>
            <text x="285" y="236">reward</text>
            <text x="450" y="236">best value at the next cell</text>
          </g>
        </svg>""")

    bellman_picture(true_q)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Every entry is consistent with its neighbour in this way. If we generalise the equation, we get:

    $$
    Q(s,a)=r+\gamma \cdot \max_{a'} Q(s',a')
    $$

    This equation is called the **Bellman optimality equation**. It tells us that a move is worth its reward plus $\gamma$ times the best Q-value in the next state. Two details complete the picture:

    - **When the episode ends, there's no next state.** If the move lands in the pit or goes through the doors, there is nothing left to look ahead to, so the second term is 0. That's why stepping through the doors from cell 4 is worth exactly +10.
    - **It holds exactly here because our game has no randomness.** Every move always leads to the same place with the same reward. In games where outcomes are random (say, a slippery floor that sometimes slides you the other way), the equation holds on average: a move is worth its _expected_ reward plus $\gamma$ times the expected best value of where it might lead, $Q(s,a)=\mathbb{E}\left[r+\gamma \max_{a'} Q(s',a')\right]$.

    We haven't come across $\gamma$ (gamma) yet: that's the **discount factor**. It allows us to count rewards that arrive later for a little less, by multiplying each step further into the future by this number, which is between 0 and 1. So far, we've been using $\gamma=1$, which is fine for our game, because the step cost (−1) already pushes the agent to hurry.

    Here is our full Q-table with different discount factor values:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    gamma_slider = mo.ui.slider(
        start=0, stop=1, step=0.05, value=1, label="discount factor γ", show_value=True
    )
    return (gamma_slider,)


@app.cell(hide_code=True)
def _(gamma_slider, mo, optimal_q, q_table_view):
    _g = gamma_slider.value
    _q = optimal_q(gamma=_g)
    mo.vstack(
        [
            gamma_slider,
            mo.md(
                f"The next reward counts in full, the one after it is multiplied by γ, "
                f"the one after that by γ<sup>2</sup>, and so on. "
                f"From the start, the +10 at the doors arrives on the 5th move, so it "
                f"counts as 10 × γ<sup>4</sup> = **{10 * _g ** 4:.2f}**."
            ),
            q_table_view(
                [(c, False, _q[0][c]) for c in (2, 3, 4)]
                + [(c, True, _q[1][c]) for c in (1, 2, 3, 4)],
                compact=True,
            ),
        ],
        align="center",
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## TD Error

    If we already had the true Q-table, acting would be easy: in every state, pick the action with the higher Q-value. But a new agent starts with an empty table, so how does it actually learn?
    """)
    return


@app.cell(hide_code=True)
def _(q_table_view):
    # A new agent knows nothing yet: every Q-value starts at 0.
    q_table_view(
        [(c, False, (0, 0)) for c in (2, 3, 4)] + [(c, True, (0, 0)) for c in (1, 2, 3, 4)],
        compact=True,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The agent cannot evaluate the Bellman equation exactly, but it can use it as a moving **target**. After every step the agent gets a reward and a next state.
    """)
    return


@app.cell(hide_code=True)
def _(AgentLoop, mo):
    mo.ui.anywidget(AgentLoop())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The agent plugs those values into the right-hand side of the Bellman equation and treats the result as a slightly better-informed estimate of $Q(s,a)$:

    $$
    \text{target} = r + \gamma \max_{a'} Q(s',a')
    $$

    Before the step, the agent's estimate of the move is a pure guess. After the step, one part of the target is real (the reward it just got), but the rest is still a guess:
    """)
    return


@app.cell(hide_code=True)
def _(AnnotatedEquation, mo):
    # Real (orange) and guessed (green) parts, the same colours as the
    # Bootstrapping note further down.
    _real, _guess = "#d97706", "#16a34a"
    mo.vstack(
        [
            mo.ui.anywidget(
                AnnotatedEquation(
                    latex=r"\text{before the step:}\quad \ann{0}{Q(s,a)}",
                    notes=[
                        {"text": "a guess: what the table says the move is worth",
                         "color": _guess, "side": "top"},
                    ],
                )
            ),
            mo.ui.anywidget(
                AnnotatedEquation(
                    latex=r"\text{after the step:}\quad \text{target} = \ann{0}{r} + \gamma\, \ann{1}{\max_{a'} Q(s',a')}",
                    notes=[
                        {"text": "real: the reward the agent just got", "color": _real, "side": "bottom"},
                        {"text": "still a guess: what the table says the next state is worth",
                         "color": _guess, "side": "top"},
                    ],
                )
            ),
        ],
        gap=1.5,
    )
    return


@app.cell(hide_code=True)
def _(mo):
    def td_step_picture(before, next_values, reward=-1, alpha=0.5):
        """One TD update for Q(3, key, →): the step, then where the table's
        value, the target and the updated value sit on a number line."""
        f = lambda v: ("−" if v < 0 else "") + f"{abs(v):g}"
        blue, orange, green = "#5670d8", "#d97706", "#16a34a"
        target = reward + max(next_values)
        after = before + alpha * (target - before)

        def card(x, cell, values, ring, ring_color):
            chips = "".join(f"""
              <g transform="translate({x + 104} {58 + a * 44})">
                <rect width="78" height="34" rx="8" fill="none" stroke-opacity="0.35"
                      stroke="currentColor" {f'stroke="{ring_color}" stroke-opacity="1" stroke-width="2.5"' if a == ring else ''}/>
                <text x="39" y="22.5" text-anchor="middle" font-size="16"
                      {f'font-weight="700" fill="{ring_color}"' if a == ring else 'fill="currentColor" opacity="0.6"'}>{'←→'[a]} {f(v)}</text>
              </g>""" for a, v in enumerate(values))
            return f"""
              <rect x="{x}" y="14" width="200" height="140" rx="14" fill="currentColor" fill-opacity="0.04"
                    stroke="currentColor" stroke-opacity="0.25"/>
              <text x="{x + 100}" y="38" text-anchor="middle" font-size="13" fill="currentColor" opacity="0.65">cell {cell} · with the key</text>
              <rect x="{x + 22}" y="66" width="62" height="62" rx="10" fill="none" stroke="currentColor" stroke-opacity="0.4"/>
              <circle cx="{x + 53}" cy="97" r="13" fill="#6b8afd"/>
              <g transform="translate({x + 58} 76) scale(0.42)" fill="none" stroke="#e0b020" stroke-width="5">
                <circle cx="10" cy="12" r="7.5"/><path d="M17 12h27M36 12v7M42 12v5" stroke-linecap="round"/>
              </g>
              {chips}"""

        # Number line from lo to hi.
        lo, hi, x0, x1, ly = 0, 6, 110, 530, 250
        X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
        ticks = "".join(
            f'<line x1="{X(v)}" x2="{X(v)}" y1="{ly - 4}" y2="{ly + 4}" stroke="currentColor" stroke-opacity="0.4"/>'
            f'<text x="{X(v)}" y="{ly + 20}" text-anchor="middle" font-size="11" fill="currentColor" opacity="0.5">{f(v)}</text>'
            for v in range(lo, hi + 1)
        )
        best = max(range(2), key=lambda a: next_values[a])
        return mo.Html(f"""
        <svg viewBox="0 0 640 340" style="width:100%;max-width:640px;display:block;margin:8px auto;font-family:system-ui,sans-serif"
             role="img" aria-label="Before the step the table says Q(3, key, →) = {f(before)}. The step gives reward {f(reward)} and the best value at cell 4 is {f(max(next_values))}, so the target is {f(target)}. After the update the value is {f(after)}.">
          <defs><marker id="tdp-head" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
            <path d="M0 0L10 5L0 10z" fill="{orange}"/></marker>
            <marker id="tdp-move" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
            <path d="M0 0L10 5L0 10z" fill="{blue}"/></marker></defs>
          {card(30, 3, (0, before), 1, blue)}
          {card(410, 4, next_values, best, green)}
          <path d="M 238 92 C 290 62, 350 62, 402 92" fill="none" stroke="{orange}" stroke-width="2.5" marker-end="url(#tdp-head)"/>
          <text x="320" y="54" text-anchor="middle" font-size="15" fill="{orange}" font-weight="600">→  reward {f(reward)}</text>

          <line x1="{x0 - 10}" x2="{x1 + 10}" y1="{ly}" y2="{ly}" stroke="currentColor" stroke-opacity="0.35"/>
          {ticks}
          {f'''<line x1="{X(before)}" x2="{X(after) - 9}" y1="{ly}" y2="{ly}" stroke="{blue}" stroke-width="3"
                marker-end="url(#tdp-move)"/>''' if X(after) - 9 > X(before) + 4 else ""}
          <circle cx="{X(before)}" cy="{ly}" r="7" fill="{blue}"/>
          <circle cx="{X(target)}" cy="{ly}" r="7" fill="{green}"/>
          <circle cx="{X(after)}" cy="{ly}" r="7" fill="none" stroke="{blue}" stroke-width="2.5" stroke-dasharray="3 2"/>

          <g text-anchor="middle" font-size="13">
            <text x="{X(before)}" y="{ly - 36}" fill="{blue}" opacity="0.85">table says now</text>
            <text x="{X(before)}" y="{ly - 18}" fill="{blue}" font-size="17" font-weight="700">{f(before)}</text>
            <text x="{X(target)}" y="{ly - 36}" fill="{green}" opacity="0.85">target</text>
            <text x="{X(target)}" y="{ly - 18}" fill="{green}" font-size="17" font-weight="700">{f(reward)} + {f(max(next_values))} = {f(target)}</text>
            <text x="{X(after)}" y="{ly + 44}" fill="{blue}">after the update: <tspan font-weight="700">{f(after)}</tspan></text>
          </g>
          <path d="M {X(before)} {ly + 62} v 8 H {X(target)} v -8" fill="none" stroke="currentColor" stroke-opacity="0.45"/>
          <text x="{(X(before) + X(target)) / 2}" y="{ly + 88}" text-anchor="middle" font-size="13"
                fill="currentColor" opacity="0.7">the gap: {f(target)} − {f(before)} = +{f(target - before)}</text>
        </svg>""")

    return (td_step_picture,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The gap between that target and what the table currently says is the **TD error**, where TD stands for _temporal difference_ (the difference between two estimates made one step apart):

    $$
    \text{TD error} = \text{target} - Q(s,a)
    $$

    The agent then moves the table entry (the Q-value estimate) slightly towards the target. The size of that move is set by the learning rate $\alpha$ (alpha), a number between 0 and 1:

    $$
    Q(s,a) \leftarrow Q(s,a) + \alpha \times \text{TD error}
    $$

    Here is one such update. Move the slider to change $\alpha$:
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    td_alpha = mo.ui.slider(
        start=0, stop=1, step=0.05, value=0.5, label="learning rate α", show_value=True
    )
    return (td_alpha,)


@app.cell(hide_code=True)
def _(mo, td_alpha, td_step_picture):
    # Halfway through learning: the table thinks → from cell 3 is worth 2,
    # and that the best move from cell 4 is worth 5.
    mo.vstack(
        [td_alpha, td_step_picture(before=2, next_values=(1, 5), alpha=td_alpha.value)],
        align="center",
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    With $\alpha=1$ the entry jumps straight to the target. With $\alpha=0$ it never changes. Values between 0.1 and 0.5 are common: a single step gives a noisy target, both because many games are random and because the target is built from the table's own still-changing estimates, so small steps average this out. Our corridor has no randomness, so even $\alpha=1$ works here (it's actually the fastest). You can try it in the example below.
    """)
    return


@app.cell(hide_code=True)
def _(AnnotatedEquation, mo):
    bootstrap_eq = mo.ui.anywidget(
        AnnotatedEquation(
            latex=r"\text{target} = \ann{0}{r} + \gamma \ann{1}{\max_{a'} Q(s',a')}",
            notes=[
                {"text": "real: the reward the agent just got", "color": "#d97706", "side": "bottom"},
                {"text": "a guess: what the table currently says the next state is worth",
                 "color": "#16a34a", "side": "top"},
            ],
        )
    )
    mo.md(f"""
    /// note | Bootstrapping
    When the agent updates $Q(s,a)$, it doesn't wait to see how the episode actually ends. It uses the reward it just got, plus what its own table currently says the next state is worth:

    {bootstrap_eq}

    Updating an estimate with another estimate like this is called **bootstrapping**.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Q-Learning: Putting It Together

    Put the three pieces together (the target, the TD error and the learning rate) and you get the whole update in one line:

    $$
    Q(s,a) \leftarrow Q(s,a) + \alpha \left[\, r + \gamma \max_{a'} Q(s',a') - Q(s,a) \,\right]
    $$

    This algorithm is called **Q-learning** (Watkins, 1989). The agent plays, and after every step it applies this one rule to the entry for the move it just made. Over many episodes, the entries it keeps visiting settle on their true Q-values.

    Here is the whole thing in action. The agent starts with an empty table and plays the corridor on its own. At every step it takes the move with the higher Q-value (picking at random when they're tied), then updates that move's Q-value with the Q-learning rule. The corridor is on the left, and the Q-table on the right: the blue outline marks the state the agent is in, and the Q-value it just updated flashes.

    Things to try:

    - **Press Play and watch the first few episodes.** The agent wanders at first. High Q-values appear next to the doors and spread backwards towards the start a little further each episode, until the agent takes the best route (+6) every time.
    - **Set $\gamma$ to 0, press Reset, then +100 episodes.** The agent now only cares about the next reward, so going back for the key looks no better than any other step. It still reaches the doors fairly often, but only by wandering around, and its reward stays far below +6.
    - **Try $\alpha = 1$ and $\alpha = 0.1$.** Because our corridor has no randomness, $\alpha = 1$ learns fastest; $\alpha = 0.1$ gets there too, just more slowly.
    - **After training, look at cells 3 and 4 without the key.** The next section explains why they're often wrong.
    """)
    return


@app.cell(hide_code=True)
def _(QLearningGame, mo):
    q_game = mo.ui.anywidget(QLearningGame(gamma=1.0, alpha=0.5))
    q_game
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Exploration Versus Exploitation

    At every step the agent faces a choice:

    - **Exploiting**: picking the action with the best Q-value so far.
    - **Exploring**: trying something else, in case the table is wrong or incomplete.

    A common compromise is epsilon-greedy: with probability $\epsilon$ (epsilon) pick a random action, otherwise pick the best one.

    In our game, the agent finds the best route without any random moves (so we use $\epsilon=0$). All entries start at 0, and every step that doesn't end the episode costs −1. Early on, a move the agent has tried quickly drops below 0, while the move it hasn't tried is still at 0 and looks better, so the agent tries that one next. (When both moves are tied, it picks one at random.) The step cost pushes it to explore on its own.

    That's enough to find the best route, but not to learn the whole table. Once the agent knows the way, it stops visiting states off that route, so their values stay wrong. We ran the example above 500 times, with 100 episodes per run. Every run found the +6 route, but in only about 3% of runs did the table pick the best move in every state. Cells 3 and 4 without the key usually point → with values around −3, while the true values favour ← (+5 and +4). Press **+100 episodes** in the example and look at those two rows.

    For more complex scenarios, this decision turns out to be crucial. Too little exploration traps the agent on a small, certain reward. Too much makes it wander, and its success falls again. In practice, $\epsilon$ usually starts high and shrinks as the table improves. We'll use this for Snake below.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## A Little Game of Snake

    We'll use everything we've covered so far to build a mini game of Snake, a one-player game on a grid. The snake moves each turn, eats food to grow, and dies if it hits a wall or itself. We'll be using a 3x3 grid. Try a turn-based version below:
    """)
    return


@app.cell(hide_code=True)
def _():
    # Snake rules and board pictures, shared by the snake widgets below.
    snake_js = """
        const N = 3;
        const DIRS = { up: [-1, 0], down: [1, 0], left: [0, -1], right: [0, 1] };
        const ARROWS = { up: "↑", down: "↓", left: "←", right: "→" };
        const ANGLE = { right: 0, down: 90, left: 180, up: -90 };
        const KEYS = { ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right",
                       w: "up", s: "down", a: "left", d: "right" };
        const same = (a, b) => a[0] === b[0] && a[1] === b[1];
        const cellIdx = ([r, c]) => r * N + c;

        function placeFood(snake) {
          const free = [];
          for (let r = 0; r < N; r++)
            for (let c = 0; c < N; c++)
              if (!snake.some((p) => same(p, [r, c]))) free.push([r, c]);
          return free.length ? free[Math.floor(Math.random() * free.length)] : null;
        }

        // The snake is a list of cells [row, col], head first.
        function newGame() {
          const snake = [[1, 1]];
          return { snake, food: placeFood(snake), dir: "right", steps: 0,
                   over: null, event: null, hit: null };
        }

        // One step. `over` becomes "wall", "body" or "won" when the game ends;
        // `event` says what this step did: "move", "eat" or one of those three.
        function step(g, dir) {
          if (g.over) return g;
          const [dr, dc] = DIRS[dir];
          const next = [g.snake[0][0] + dr, g.snake[0][1] + dc];
          g.steps += 1;
          g.dir = dir;
          if (next[0] < 0 || next[0] >= N || next[1] < 0 || next[1] >= N) {
            g.over = g.event = "wall"; g.hit = next; return g;
          }
          const eats = g.food !== null && same(next, g.food);
          // The tail moves out of the way unless the snake grows, so stepping onto it is fine.
          const body = eats ? g.snake : g.snake.slice(0, -1);
          if (body.some((p) => same(p, next))) {
            g.over = g.event = "body"; g.hit = next; return g;
          }
          g.snake = [next, ...body];
          g.event = eats ? "eat" : "move";
          if (eats) {
            g.food = placeFood(g.snake);
            if (!g.food) g.over = g.event = "won";
          }
          return g;
        }

        // The snake can never turn straight back, not even at length 1 (it starts heading right).
        function reverses(g, dir) {
          const [dr, dc] = DIRS[dir], [cr, cc] = DIRS[g.dir];
          return dr === -cr && dc === -cc;
        }

        function statusText(g) {
          const len = `length ${g.snake.length}/${N * N}`;
          const s = `${g.steps} step${g.steps === 1 ? "" : "s"}`;
          if (g.over === "wall") return `Hit the wall after ${s}, ${len}.`;
          if (g.over === "body") return `Ran into its own body after ${s}, ${len}.`;
          if (g.over === "won") return `You filled the whole board in ${s}!`;
          return `${s} · ${len}`;
        }

        function sync(model, g) {
          model.set("length", g.snake.length);
          model.set("steps", g.steps);
          model.set("outcome", g.over || "");
          model.save_changes();
        }

        // Run fn(k) for k going from 0 to 1 over `ms` milliseconds; returns a cancel function.
        function animate(ms, fn) {
          const t0 = performance.now();
          let id;
          const frame = (t) => {
            const k = Math.min(1, (t - t0) / ms);
            fn(k);
            if (k < 1) id = requestAnimationFrame(frame);
          };
          id = requestAnimationFrame(frame);
          return () => cancelAnimationFrame(id);
        }
        const lerp = (a, b, e) => [a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e];
        const easeOut = (k) => 1 - (1 - k) ** 3;
        // Mid-move, each joint slides from where it was towards where it is now
        // (which is where the joint in front of it was), so the body follows the head.
        const between = (prev, now, e) => now.map((p, i) => lerp(prev[Math.min(i, prev.length - 1)], p, e));
        // A head that nudges towards what it hit and springs back.
        const bump = (now, hit, k) => [lerp(now[0], hit, 0.3 * Math.sin(Math.PI * k)), ...now.slice(1)];

        // Pictures of a board as SVG strings, for the quiz and the Q-table.
        const xyOf = ([r, c]) => [c * 100 + 50, r * 100 + 50];
        const BOARD_CELLS = Array.from({ length: N * N }, (_, i) => {
          const r = Math.floor(i / N), c = i % N;
          return `<rect x="${c * 100 + 5}" y="${r * 100 + 5}" width="90" height="90" rx="14"
            fill="currentColor" fill-opacity="0.06" stroke="currentColor" stroke-opacity="0.25" stroke-width="2"/>`;
        }).join("");
        const appleSvg = ([x, y], s = 1) => `
          <g transform="translate(${x} ${y}) scale(${s})">
            <circle r="21" cy="4" fill="#e5484d"/>
            <path d="M0 -15 q1 -8 6 -12" fill="none" stroke="#6b4423" stroke-width="3.5" stroke-linecap="round"/>
            <path d="M3 -15 q9 -13 19 -6 q-9 10 -19 6z" fill="#30a46c"/>
          </g>`;

        // The 3x3 array the agent sees: 0 empty, 1 food, 2 head, 3 body.
        function boardArray(g) {
          const a = Array(N * N).fill(0);
          if (g.food) a[cellIdx(g.food)] = 1;
          g.snake.forEach((p, i) => (a[cellIdx(p)] = i === 0 ? 2 : 3));
          return a;
        }

        // A game position as we see it: the snake drawn in order, with eyes.
        function gameSvg(g, cls = "") {
          const pts = g.snake.map(xyOf);
          const d = pts.length < 2 ? "" : "M" + pts.map((p) => p.join(" ")).join("L");
          const dead = g.over === "wall" || g.over === "body";
          const eyes = dead
            ? `<path d="M4 -18l10 10M14 -18l-10 10M4 8l10 10M14 8l-10 10" stroke="#1d2333" stroke-width="3.5" stroke-linecap="round"/>`
            : `<circle cx="9" cy="-13" r="8.5" fill="#fff"/><circle cx="9" cy="13" r="8.5" fill="#fff"/>
               <circle cx="12.5" cy="-13" r="4.2" fill="#1d2333"/><circle cx="12.5" cy="13" r="4.2" fill="#1d2333"/>`;
          return `
            <svg viewBox="0 0 300 300" class="${cls}" role="img" aria-label="Snake board">
              ${BOARD_CELLS}
              ${g.food ? appleSvg(xyOf(g.food)) : ""}
              <path d="${d}" fill="none" stroke="${dead ? "#8a90a0" : "#5670d8"}" stroke-width="54"
                    stroke-linecap="round" stroke-linejoin="round"/>
              <path d="${d}" fill="none" stroke="${dead ? "#b4bac8" : "#7d97fd"}" stroke-width="44"
                    stroke-linecap="round" stroke-linejoin="round"/>
              <g transform="translate(${pts[0].join(" ")}) rotate(${ANGLE[g.dir]})">
                <circle r="30" fill="${dead ? "#9aa0ae" : "#6b8afd"}"/>${eyes}
              </g>
            </svg>`;
        }

        // What the agent sees: only the array. It doesn't know the order of the
        // body or which way the snake is heading, so the body is drawn as loose blocks.
        function arraySvg(arr, cls = "") {
          const parts = arr.map((v, i) => {
            const p = xyOf([Math.floor(i / N), i % N]);
            if (v === 1) return appleSvg(p, 1.15);
            if (v === 2) return `<circle cx="${p[0]}" cy="${p[1]}" r="32" fill="#5670d8"/>`;
            if (v === 3) return `<rect x="${p[0] - 30}" y="${p[1] - 30}" width="60" height="60" rx="16" fill="#7d97fd"/>`;
            return "";
          }).join("");
          return `<svg viewBox="0 0 300 300" class="${cls}" role="img"
                    aria-label="State ${arr.join("")}">${BOARD_CELLS}${parts}</svg>`;
        }
    """
    return (snake_js,)


@app.cell(hide_code=True)
def _(anywidget, snake_js, traitlets):
    class Snake(anywidget.AnyWidget):
        """Turn-based snake on a 3x3 board, played in the browser. It reports
        the length, the number of steps and the outcome back to Python after
        every step.
        """

        length = traitlets.Int(1).tag(sync=True)
        steps = traitlets.Int(0).tag(sync=True)
        outcome = traitlets.Unicode("").tag(sync=True)  # "", "wall", "body" or "won"

        _esm = snake_js + """
        function render({ model, el }) {
          const S = 100, uid = Math.random().toString(36).slice(2, 8);
          const cells = [];
          for (let r = 0; r < N; r++)
            for (let c = 0; c < N; c++)
              cells.push(`<rect x="${c * S + 5}" y="${r * S + 5}" width="${S - 10}" height="${S - 10}" rx="14" class="sa-cell"/>`);
          el.innerHTML = `
            <div class="sa" tabindex="0" aria-label="Snake on a 3 by 3 board. Use the arrow keys to move.">
              <svg viewBox="0 0 300 300" class="sa-board" aria-hidden="true">
                <defs>
                  <radialGradient id="sa-live-${uid}" cx="38%" cy="35%" r="70%">
                    <stop offset="0" stop-color="#8ea6ff"/><stop offset="0.6" stop-color="#6b8afd"/><stop offset="1" stop-color="#5670d8"/>
                  </radialGradient>
                  <radialGradient id="sa-dead-${uid}" cx="38%" cy="35%" r="70%">
                    <stop offset="0" stop-color="#c3c8d4"/><stop offset="1" stop-color="#8a90a0"/>
                  </radialGradient>
                </defs>
                ${cells.join("")}
                <g class="sa-food"><g class="sa-apple">
                  <circle r="21" cy="4" class="fruit"/>
                  <path d="M0 -15 q1 -8 6 -12" class="stem"/>
                  <path d="M3 -15 q9 -13 19 -6 q-9 10 -19 6z" class="leaf"/>
                  <ellipse rx="4.5" ry="6.5" cx="-9" cy="-3" class="shine"/>
                </g></g>
                <path class="sa-edge"/><path class="sa-body"/>
                <g class="sa-head">
                  <circle r="30" class="skull"/>
                  <g class="eyes">
                    <circle cx="9" cy="-13" r="8.5" class="white"/><circle cx="9" cy="13" r="8.5" class="white"/>
                    <circle cx="12.5" cy="-13" r="4.2" class="pupil"/><circle cx="12.5" cy="13" r="4.2" class="pupil"/>
                  </g>
                  <path class="xeyes" d="M4 -18l10 10M14 -18l-10 10M4 8l10 10M14 8l-10 10"/>
                </g>
              </svg>
              <div class="sa-bar">
                <div class="sa-pad">
                  ${["left", "up", "down", "right"].map((d) => `<button data-d="${d}" aria-label="${d}">${ARROWS[d]}</button>`).join("")}
                </div>
                <span class="sa-status"></span>
                <button class="sa-reset">↺ Restart</button>
              </div>
            </div>`;

          const root = el.querySelector(".sa");
          const body = el.querySelector(".sa-body"), edge = el.querySelector(".sa-edge");
          const head = el.querySelector(".sa-head"), skull = el.querySelector(".skull");
          const food = el.querySelector(".sa-food"), apple = el.querySelector(".sa-apple");
          const status = el.querySelector(".sa-status");
          const xy = ([r, c]) => [c * S + S / 2, r * S + S / 2];
          let g, cancel = () => {};

          function paint(cellPts) {
            const pts = cellPts.map(xy);
            const d = pts.length < 2 ? "" : "M" + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L");
            body.setAttribute("d", d);
            edge.setAttribute("d", d);
            head.setAttribute("transform", `translate(${pts[0][0]} ${pts[0][1]}) rotate(${ANGLE[g.dir]})`);
          }

          function update(newFood) {
            const dead = g.over === "wall" || g.over === "body";
            root.classList.toggle("dead", dead);
            root.classList.toggle("won", g.over === "won");
            skull.setAttribute("fill", `url(#sa-${dead ? "dead" : "live"}-${uid})`);
            food.style.display = g.food ? "" : "none";
            if (g.food) {
              const [x, y] = xy(g.food);
              food.setAttribute("transform", `translate(${x} ${y})`);
              if (newFood) { apple.classList.remove("pop"); void apple.getBBox(); apple.classList.add("pop"); }
            }
            // The button that would turn the snake straight back is disabled.
            el.querySelectorAll("[data-d]").forEach((b) => (b.disabled = !!g.over || reverses(g, b.dataset.d)));
            status.textContent = !g.over && g.steps === 0 ? "Use the arrow keys or the buttons." : statusText(g);
            status.className = `sa-status ${dead ? "lose" : g.over === "won" ? "win" : ""}`;
            sync(model, g);
          }

          function reset() {
            cancel();
            g = newGame();
            paint(g.snake);
            update(true);
          }

          function play(dir) {
            if (g.over || reverses(g, dir)) return;
            const before = g.snake;
            step(g, dir);
            cancel();
            if (g.event === "wall" || g.event === "body") {
              const hit = g.hit;
              cancel = animate(320, (k) => paint(bump(g.snake, hit, k)));
            } else {
              const now = g.snake;
              cancel = animate(150, (k) => paint(between(before, now, easeOut(k))));
            }
            update(g.event === "eat");
          }

          el.querySelectorAll("[data-d]").forEach((b) =>
            b.addEventListener("click", () => { play(b.dataset.d); root.focus(); }));
          el.querySelector(".sa-reset").addEventListener("click", () => { reset(); root.focus(); });
          root.addEventListener("keydown", (e) => {
            const dir = KEYS[e.key] || KEYS[e.key.toLowerCase()];
            if (dir) play(dir);
            else if (e.key === "r" || e.key === "R" || (g.over && (e.key === "Enter" || e.key === " "))) reset();
            else return;
            e.preventDefault();
          });
          reset();
          return () => cancel();
        }
        export default { render };
        """

        _css = """
        .sa { display: flex; flex-direction: column; gap: 12px; max-width: 400px;
              margin: 0 auto; font-family: system-ui, sans-serif; outline: none; }
        .sa-board { width: 100%; height: auto; display: block; overflow: visible; }
        .sa-cell { fill: #8881; stroke: #8884; stroke-width: 1.5; }
        .sa:focus-visible .sa-cell { stroke: #6b8afd88; }
        .sa-edge, .sa-body { fill: none; stroke-linecap: round; stroke-linejoin: round; }
        .sa-edge { stroke: #5670d8; stroke-width: 54; }
        .sa-body { stroke: #7d97fd; stroke-width: 44; }
        .sa.dead .sa-edge { stroke: #8a90a0; }
        .sa.dead .sa-body { stroke: #b4bac8; }
        .sa-head .white { fill: #fff; }
        .sa-head .pupil { fill: #1d2333; }
        .sa-head .xeyes { display: none; fill: none; stroke: #1d2333; stroke-width: 3.5;
                          stroke-linecap: round; }
        .sa.dead .eyes { display: none; }
        .sa.dead .xeyes { display: inline; }
        .sa-apple .fruit { fill: #e5484d; }
        .sa-apple .stem { fill: none; stroke: #6b4423; stroke-width: 3.5; stroke-linecap: round; }
        .sa-apple .leaf { fill: #30a46c; }
        .sa-apple .shine { fill: #fff; opacity: 0.35; }
        .sa-apple { transform-box: fill-box; transform-origin: center; }
        .sa-apple.pop { animation: sa-pop 0.35s 0.1s ease-out both; }
        @keyframes sa-pop { from { transform: scale(0); } 70% { transform: scale(1.15); }
                            to { transform: scale(1); } }
        .sa.won .sa-board { animation: sa-cheer 0.6s ease 2; }
        @keyframes sa-cheer { 50% { transform: scale(1.03); } }

        .sa-bar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
        .sa-pad { display: flex; gap: 4px; }
        .sa-bar button { font: inherit; font-size: 14px; padding: 6px 12px; border-radius: 8px;
                         border: 1px solid #8886; background: transparent; color: inherit;
                         cursor: pointer; }
        .sa-pad button { width: 34px; padding: 6px 0; }
        .sa-bar button:hover:not(:disabled) { background: #8882; }
        .sa-bar button:disabled { opacity: 0.4; cursor: default; }
        .sa-status { flex: 1; font-size: 14px; opacity: 0.8; font-variant-numeric: tabular-nums; }
        .sa-status.win { color: #16a34a; opacity: 1; font-weight: 600; }
        .sa-status.lose { color: #dc2626; opacity: 1; font-weight: 600; }
        """

    return (Snake,)


@app.cell(hide_code=True)
def _(Snake, mo):
    snake_game = mo.ui.anywidget(Snake())
    snake_game
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    First, we need to decide what rewards we'll be using. To keep things simple:

    - +10 for winning (filling the whole board)
    - −10 for losing (hitting a wall or itself)
    - +1 for eating food
    - 0 for every other step

    There's no step cost here. Instead, a discount factor below 1 (γ = 0.9 by default) makes later food worth less, and an episode that drags on for 50 steps is cut short.

    When designing an agent, we need to decide what the **state** is (what the agent can see) and what **actions** the agent can perform. We'll keep it simple:

    - The state is the full board (this isn't ideal, as we'll see in "When Tables Break", but for now it's sufficient)
    - The actions are: turn left, go forward, turn right (relative to the direction the snake is heading)

    Let's think about representing the full board in numbers. We can think of the board as a 3x3 array. If a cell is empty, we can represent it with zero. Similarly:

    - Food is represented with 1
    - Snake's head is represented with 2
    - Snake's body is represented with 3
    """)
    return


@app.cell(hide_code=True)
def _(anywidget, snake_js, traitlets):
    class StateQuiz(anywidget.AnyWidget):
        """Three snake positions to write down as 3x3 arrays. `correct` is the
        number of boards answered correctly at the last check.
        """

        correct = traitlets.Int(0).tag(sync=True)

        _esm = snake_js + """
        // Three positions to translate into arrays, from short to long.
        const QUESTIONS = [
          { snake: [[1, 1]], dir: "right", food: [0, 0] },
          { snake: [[0, 2], [1, 2], [1, 1]], dir: "up", food: [2, 0] },
          { snake: [[2, 1], [2, 2], [1, 2], [1, 1], [0, 1]], dir: "left", food: [0, 0] },
        ];

        function render({ model, el }) {
          el.innerHTML = `
            <div class="sq">
              <div class="sq-cards">
                ${QUESTIONS.map((q, i) => `
                  <div class="sq-card" data-q="${i}">
                    <span class="sq-n">${i + 1}.</span>
                    ${gameSvg(q, "sq-pic")}
                    <span class="sq-arrow">→</span>
                    <div class="sq-grid">
                      ${Array.from({ length: N * N }, (_, j) => `<input data-j="${j}" inputmode="numeric" maxlength="1"
                        autocomplete="off" aria-label="Board ${i + 1}, row ${Math.floor(j / N) + 1}, column ${(j % N) + 1}">`).join("")}
                    </div>
                  </div>`).join("")}
              </div>
              <div class="sq-bar">
                <button class="sq-check">Check answers</button>
                <button class="sq-show">Show answers</button>
                <span class="sq-result">Empty boxes count as 0.</span>
              </div>
            </div>`;

          const cards = [...el.querySelectorAll(".sq-card")];
          const result = el.querySelector(".sq-result");
          const inputs = (card) => [...card.querySelectorAll("input")];

          cards.forEach((card) => {
            const boxes = inputs(card);
            boxes.forEach((box, j) => {
              box.addEventListener("input", () => {
                box.value = box.value.replace(/[^0-3]/g, "").slice(-1);
                card.classList.remove("checked");
                if (box.value && j < boxes.length - 1) boxes[j + 1].focus();
              });
              box.addEventListener("keydown", (e) => {
                const move = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -N, ArrowDown: N }[e.key]
                  ?? (e.key === "Backspace" && !box.value ? -1 : 0);
                if (!move || !boxes[j + move]) return;
                e.preventDefault();
                boxes[j + move].focus();
              });
              box.addEventListener("focus", () => box.select());
            });
          });

          el.querySelector(".sq-check").addEventListener("click", () => {
            let right = 0;
            cards.forEach((card, i) => {
              const want = boardArray(QUESTIONS[i]);
              let ok = true;
              inputs(card).forEach((box, j) => {
                const good = (+box.value || 0) === want[j];
                box.classList.toggle("ok", good);
                box.classList.toggle("bad", !good);
                ok = ok && good;
              });
              card.classList.add("checked");
              card.classList.toggle("correct", ok);
              right += ok;
            });
            result.textContent = right === cards.length
              ? "All correct!"
              : `${right} of ${cards.length} correct. Red boxes are wrong: empty 0, food 1, head 2, body 3.`;
            result.className = `sq-result ${right === cards.length ? "win" : "lose"}`;
            model.set("correct", right);
            model.save_changes();
          });

          el.querySelector(".sq-show").addEventListener("click", () => {
            cards.forEach((card, i) => {
              const want = boardArray(QUESTIONS[i]);
              inputs(card).forEach((box, j) => {
                box.value = want[j];
                box.classList.remove("ok", "bad");
              });
              card.classList.remove("checked", "correct");
            });
            result.textContent = "Here are the answers. Compare them with the pictures.";
            result.className = "sq-result";
          });
        }
        export default { render };
        """

        _css = """
        .sq { display: flex; flex-direction: column; gap: 14px; font-family: system-ui, sans-serif; }
        .sq-cards { display: flex; flex-wrap: wrap; gap: 14px 28px; justify-content: center; }
        .sq-card { display: flex; align-items: center; gap: 10px; }
        .sq-n { font-size: 14px; opacity: 0.6; align-self: flex-start; }
        .sq-pic { width: 96px; height: 96px; display: block; }
        .sq-arrow { opacity: 0.5; font-size: 18px; }
        .sq-grid { display: grid; grid-template-columns: repeat(3, 30px); gap: 4px;
                   padding: 4px; border-left: 2px solid #8888; border-right: 2px solid #8888;
                   border-radius: 6px; }
        .sq-grid input { width: 30px; height: 30px; box-sizing: border-box; padding: 0;
                         text-align: center; font: 600 15px ui-monospace, "SF Mono", Menlo, monospace;
                         border: 1px solid #8886; border-radius: 6px; background: transparent;
                         color: inherit; }
        .sq-grid input:focus { outline: 2px solid #6b8afd; outline-offset: 0; border-color: transparent; }
        .sq-grid input::placeholder { color: inherit; opacity: 0.3; }
        .sq-card.checked input.ok { background: #16a34a1f; border-color: #16a34a99; }
        .sq-card.checked input.bad { background: #dc26261f; border-color: #dc2626; }
        .sq-bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: center; }
        .sq-bar button { font: inherit; font-size: 14px; padding: 6px 12px; border-radius: 8px;
                         border: 1px solid #8886; background: transparent; color: inherit; cursor: pointer; }
        .sq-bar button:hover { background: #8882; }
        .sq-bar .sq-check { background: #5670d8; border-color: #5670d8; color: #fff; }
        .sq-bar .sq-check:hover { background: #4a62c4; }
        .sq-result { font-size: 14px; opacity: 0.8; }
        .sq-result.win { color: #16a34a; opacity: 1; font-weight: 600; }
        .sq-result.lose { color: #dc2626; opacity: 1; }
        """

    return (StateQuiz,)


@app.cell(hide_code=True)
def _(StateQuiz, mo):
    state_quiz = mo.ui.anywidget(StateQuiz())
    state_quiz
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Finally, we need to decide what the **discount factor**, **learning rate**, and **epsilon** are. In this game, we'll use epsilon shrinking, so the agent explores a lot at first and less as its table improves:

    /// note | $\epsilon$ shrinking
    At first the agent knows nothing, so it should explore a lot: with probability $\epsilon$ it picks a random move instead of the one its table rates best. As the table improves, $\epsilon$ shrinks after every episode, so the agent gradually switches from trying things out to using what it has learned.

    The most common version is exponential decay with a floor:

    $$
    \epsilon_t = \max\left(\epsilon_{\min},\ \epsilon_0 \cdot d^{\,t}\right)
    $$

    Here $t$ is the episode number, $\epsilon_0$ is the starting value, $d$ is the decay rate (a number slightly below 1), and $\epsilon_{\min}$ is a floor, so the agent never stops exploring completely. The trainer below starts with $\epsilon_0 = 1$ (every move is random), $d = 0.995$ and $\epsilon_{\min} = 0.05$, so $\epsilon$ drops to about 0.61 after 100 episodes and stays at 0.05 from about episode 600.
    ///

    Try setting all these parameters below in the `Settings` menu and watch how the agent learns. The win rate is over the last 100 episodes.

    Things to try:

    - **Press +1000 a few times.** For the first thousand episodes the agent almost never wins. After a few thousand, it fills the board in roughly 15–25% of episodes, and then it stops improving. "When Tables Break" below explains why.
    - **Set the learning rate α to 1, press Reset, then train again.** In the corridor α = 1 was the fastest, but here it does much worse, because the food appears in a random place, so one step is a noisy sample.
    - **Set the discount γ to 0, press Reset, then train again.** The agent now only cares about the next reward, so it learns to win much more slowly.
    """)
    return


@app.cell(hide_code=True)
def _(anywidget, snake_js, traitlets):
    class SnakeTrainer(anywidget.AnyWidget):
        """Q-learning on the 3x3 snake, in the browser. The state is the board
        as a 3x3 array, the actions are turn left, go forward and turn right,
        and exploration is epsilon-greedy with epsilon shrinking per episode.

        The Q-table lists every state seen so far, each drawn as a small picture
        of its array. The total reward of every episode and the number of
        states seen are synced back to Python.
        """

        gamma = traitlets.Float(0.9).tag(sync=True)
        alpha = traitlets.Float(0.3).tag(sync=True)
        eps0 = traitlets.Float(1.0).tag(sync=True)
        decay = traitlets.Float(0.995).tag(sync=True)
        eps_min = traitlets.Float(0.05).tag(sync=True)
        episode_rewards = traitlets.List(traitlets.Float()).tag(sync=True)
        n_states = traitlets.Int(0).tag(sync=True)

        _esm = snake_js + """

        // Q-learning on the 3x3 snake, shared by the trainer designs.
        const REWARD = { move: 0, eat: 1, won: 10, wall: -10, body: -10 };
        const BEST = 17;          // eat 7 times (+1 each), then fill the board (+10)
        const MAX_STEPS = 50;     // an episode that drags on this long is cut short
        const DELAY = 220, WINDOW = 50, ROW_H = 46;
        // The agent's actions are relative to where the snake is heading.
        const ACTIONS = [
          { icon: "↰", name: "left" }, { icon: "↑", name: "forward" }, { icon: "↱", name: "right" },
        ];
        const TURN_LEFT = { up: "left", left: "down", down: "right", right: "up" };
        const TURN_RIGHT = { up: "right", right: "down", down: "left", left: "up" };
        const absDir = (dir, a) => (a === 0 ? TURN_LEFT[dir] : a === 2 ? TURN_RIGHT[dir] : dir);
        const OUT = {
          won: { color: "#16a34a", text: "filled the board" },
          wall: { color: "#dc2626", text: "hit the wall" },
          body: { color: "#ea580c", text: "ran into itself" },
          timeout: { color: "#8a8f99", text: "ran out of steps" },
        };
        const PARAMS = [
          { p: "gamma", label: "discount γ", min: 0, max: 1, step: 0.05, digits: 2,
            hint: "How much future rewards count." },
          { p: "alpha", label: "learning rate α", min: 0.05, max: 1, step: 0.05, digits: 2,
            hint: "How far each update moves a value." },
          { p: "eps0", label: "start ε₀", min: 0, max: 1, step: 0.05, digits: 2,
            hint: "Chance of a random move in the first episode." },
          { p: "decay", label: "decay d", min: 0.9, max: 0.999, step: 0.001, digits: 3,
            hint: "ε is multiplied by this after every episode." },
          { p: "eps_min", label: "floor ε_min", min: 0, max: 0.3, step: 0.01, digits: 2,
            hint: "ε never drops below this." },
        ];
        const fmt = (v, d = 1) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d);
        const qColor = (v) => v === 0 ? "transparent"
          : v > 0 ? `rgba(22, 163, 74, ${Math.min(1, v / 10) * 0.45})`
          : `rgba(220, 38, 38, ${Math.min(1, -v / 10) * 0.45})`;

        // The agent, its Q-table and the game it is playing. Every state gets a
        // row the first time the agent sees it; `keys` keeps that order.
        function makeAgent(params) {
          const A = {};
          A.reset = () => {
            A.Q = new Map(); A.keys = []; A.index = new Map(); A.history = [];
            A.start();
          };
          A.row = (key) => {
            if (!A.Q.has(key)) { A.Q.set(key, [0, 0, 0]); A.index.set(key, A.keys.length); A.keys.push(key); }
            return A.Q.get(key);
          };
          A.key = () => boardArray(A.g).join("");
          A.epsilon = () => Math.max(params.eps_min, params.eps0 * params.decay ** A.history.length);
          A.start = () => {
            A.g = newGame(); A.steps = 0; A.total = 0; A.ended = null; A.last = null;
            A.row(A.key());
          };
          // Epsilon-greedy: a random action with probability ε, otherwise the
          // best one (a tie broken at random).
          A.choose = (vals) => {
            if (Math.random() < A.epsilon()) return Math.floor(Math.random() * 3);
            const best = Math.max(...vals);
            const top = [0, 1, 2].filter((a) => vals[a] === best);
            return top[Math.floor(Math.random() * top.length)];
          };
          // One step and a TD update of the action just taken. After an episode
          // ends, the next call starts a new one, so the end stays on screen for a moment.
          A.tick = () => {
            if (A.ended) { A.start(); return; }
            const s = A.key(), vals = A.row(s), a = A.choose(vals);
            step(A.g, absDir(A.g.dir, a));
            A.steps += 1;
            const r = REWARD[A.g.event];
            A.total += r;
            const next = A.g.over ? 0 : Math.max(...A.row(A.key()));
            vals[a] += params.alpha * (r + params.gamma * next - vals[a]);
            A.last = { s, a, t: performance.now() };
            A.ended = A.g.over || (A.steps >= MAX_STEPS ? "timeout" : null);
            if (A.ended) A.history.push({ total: A.total, outcome: A.ended, length: A.g.snake.length });
          };
          A.train = (n) => {
            const goal = A.history.length + n;
            while (A.history.length < goal) A.tick();  // every episode ends within MAX_STEPS
            A.last = null;
          };
          A.stats = () => {
            const recent = A.history.slice(-100), n = recent.length || 1;
            return {
              n: recent.length,
              won: Math.round((100 * recent.filter((h) => h.outcome === "won").length) / n),
              length: recent.reduce((t, h) => t + h.length, 0) / n,
            };
          };
          A.reset();
          return A;
        }

        function statusHtml(A) {
          const ep = A.history.length + (A.ended ? 0 : 1);
          return A.ended
            ? `<b style="color:${OUT[A.ended].color}">Episode ${ep}: ${OUT[A.ended].text}, total ${fmt(A.total, 0)}</b>`
            : `Episode ${ep} · step ${A.steps} · reward ${fmt(A.total, 0)}`;
        }

        // Average total reward over the last WINDOW episodes, as a line.
        function chartSvg(history) {
          const W = 300, H = 90, L = 26, R = 8, T = 6, B = 6, lo = -10, hi = BEST;
          const n = history.length, slots = Math.max(100, n);
          const x = (i) => L + ((i + 0.5) / slots) * (W - L - R);
          const y = (v) => T + ((hi - v) / (hi - lo)) * (H - T - B);
          const every = Math.max(1, Math.ceil(n / 300));
          let sum = 0;
          const pts = [];
          history.forEach((h, i) => {
            sum += h.total - (i >= WINDOW ? history[i - WINDOW].total : 0);
            if (i % every === 0 || i === n - 1) pts.push(`${x(i).toFixed(1)},${y(sum / Math.min(i + 1, WINDOW)).toFixed(1)}`);
          });
          const ticks = [-10, 0, 10].map((v) => `
            <line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="${v === 0 ? "zero" : "grid"}"/>
            <text x="${L - 5}" y="${y(v)}" class="tick">${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)}</text>`).join("");
          return `
            <svg viewBox="0 0 ${W} ${H}" class="st-svg" role="img" aria-label="Average total reward per episode">
              ${ticks}
              <line x1="${L}" x2="${W - R}" y1="${y(BEST)}" y2="${y(BEST)}" class="best"/>
              ${pts.length > 1 ? `<polyline points="${pts.join(" ")}" class="line"/>` : ""}
              ${n ? "" : `<text x="${(L + W - R) / 2}" y="${y(4)}" class="empty">Train to see the agent improve</text>`}
            </svg>`;
        }

        // The whole Q-table in a scrolling box. Only the rows in view are drawn,
        // so it stays fast with a couple of thousand states.
        function qTable(host, A) {
          host.innerHTML = `
            <div class="qt">
              <div class="qt-row qt-headrow"><span>state</span>${ACTIONS.map((a) => `<span>${a.icon} ${a.name}</span>`).join("")}</div>
              <div class="qt-scroll"><div class="qt-inner"></div></div>
            </div>`;
          const scroll = host.querySelector(".qt-scroll"), inner = host.querySelector(".qt-inner");
          let pending = false;

          function rowHtml(i, current) {
            const key = A.keys[i], vals = A.Q.get(key), best = Math.max(...vals);
            // The value just updated flashes; the delay keeps the flash in step when rows are redrawn.
            const since = A.last && A.last.s === key ? performance.now() - A.last.t : Infinity;
            return `<div class="qt-row ${current ? "current" : ""}" style="top:${i * ROW_H}px">
              <span class="qt-state" title="state ${i + 1}: ${key}">${arraySvg([...key].map(Number), "qt-pic")}</span>
              ${vals.map((v, a) => {
                const flash = since < 900 && A.last.a === a;
                return `<span class="qt-v ${v === best && v !== 0 ? "best" : ""} ${flash ? "flash" : ""}"
                  style="background:${qColor(v)};${flash ? `animation-delay:-${Math.round(since)}ms` : ""}">${fmt(v)}</span>`;
              }).join("")}
            </div>`;
          }

          function draw() {
            pending = false;
            const n = A.keys.length, h = scroll.clientHeight || 400;
            inner.style.height = `${n * ROW_H}px`;
            const first = Math.max(0, Math.floor(scroll.scrollTop / ROW_H) - 3);
            const last = Math.min(n, first + Math.ceil(h / ROW_H) + 6);
            const cur = A.ended ? -1 : A.index.get(A.key());
            let html = "";
            for (let i = first; i < last; i++) html += rowHtml(i, i === cur);
            inner.innerHTML = html;
          }
          scroll.addEventListener("scroll", () => {
            if (!pending) { pending = true; requestAnimationFrame(draw); }
          });

          return {
            // With `follow`, scroll so the current state's row is in view.
            update({ follow = false } = {}) {
              if (follow && !A.ended && scroll.clientHeight) {
                const top = A.index.get(A.key()) * ROW_H, h = scroll.clientHeight;
                if (top < scroll.scrollTop || top + ROW_H > scroll.scrollTop + h)
                  scroll.scrollTop = top - h / 2 + ROW_H / 2;
              }
              draw();
            },
          };
        }

        function readParams(model) {
          return Object.fromEntries(PARAMS.map(({ p }) => [p, model.get(p)]));
        }

        function slidersHtml(hints = false) {
          return PARAMS.map(({ p, label, min, max, step, hint }) => `
            <label class="st-slider">
              <span class="st-slider-label">${label}${hints ? `<small>${hint}</small>` : ""}</span>
              <input type="range" data-p="${p}" min="${min}" max="${max}" step="${step}">
              <output data-o="${p}"></output>
            </label>`).join("");
        }

        function bindSliders(el, model, params, onChange) {
          for (const { p, digits } of PARAMS) {
            const input = el.querySelector(`[data-p="${p}"]`), out = el.querySelector(`[data-o="${p}"]`);
            input.value = params[p];
            out.textContent = params[p].toFixed(digits);
            input.addEventListener("input", () => {
              params[p] = +input.value;
              out.textContent = params[p].toFixed(digits);
              model.set(p, params[p]);
              model.save_changes();
              onChange();
            });
          }
        }

        function controlsHtml({ compact = false } = {}) {
          const play = compact ? ["▶", "❚❚"] : ["▶ Play", "❚❚ Pause"];
          return `
            <button data-x="play" class="st-primary" data-off="${play[0]}" data-on="${play[1]}"
              aria-label="Play or pause">${play[0]}</button>
            <button data-x="step">Step</button>
            <button data-x="fast" data-n="100">+100${compact ? "" : " episodes"}</button>
            <button data-x="fast" data-n="1000">+1000</button>
            <button data-x="reset" aria-label="Reset">↺${compact ? "" : " Reset"}</button>`;
        }

        // Wire the buttons from controlsHtml. `draw({ follow })` redraws the view.
        // Returns a function that stops the play loop.
        function bindControls(el, A, draw) {
          const playBtn = el.querySelector('[data-x="play"]');
          let timer = null;
          const stop = () => {
            clearTimeout(timer); timer = null;
            playBtn.textContent = playBtn.dataset.off;
          };
          const loop = () => { A.tick(); draw({ follow: true }); timer = setTimeout(loop, DELAY); };
          playBtn.addEventListener("click", () => {
            if (timer) return stop();
            playBtn.textContent = playBtn.dataset.on;
            loop();
          });
          el.querySelector('[data-x="step"]').addEventListener("click", () => { stop(); A.tick(); draw({ follow: true }); });
          el.querySelectorAll('[data-x="fast"]').forEach((b) => b.addEventListener("click", () => {
            stop(); A.train(+b.dataset.n); draw({});
          }));
          el.querySelector('[data-x="reset"]').addEventListener("click", () => { stop(); A.reset(); draw({}); });
          return stop;
        }

        function syncModel(model, A) {
          model.set("episode_rewards", A.history.map((h) => h.total));
          model.set("n_states", A.Q.size);
          model.save_changes();
        }

        // A toolbar on top (controls and a settings pop-up); below it the board
        // next to a panel with two tabs: the Q-table and the progress so far.
        function render({ model, el }) {
          const params = readParams(model);
          const A = makeAgent(params);
          el.innerHTML = `
            <div class="st st-c">
              <div class="st-c-toolbar">
                <div class="st-bar">${controlsHtml({ compact: true })}</div>
                <span class="st-c-info"></span>
                <div class="st-c-gearwrap">
                  <button class="st-c-gear" aria-expanded="false">⚙ Settings</button>
                  <div class="st-c-pop" hidden>${slidersHtml()}</div>
                </div>
              </div>
              <div class="st-c-main">
                <div class="st-c-game">
                  <div class="st-c-board"></div>
                  <div class="st-status"></div>
                </div>
                <div class="st-c-tablewrap">
                  <div class="st-c-tabs" role="tablist">
                    <button role="tab" data-tab="q">Q-table <span class="st-c-count"></span></button>
                    <button role="tab" data-tab="progress">Progress</button>
                  </div>
                  <div class="st-c-panel" data-panel="q"><div class="st-c-table"></div></div>
                  <div class="st-c-panel" data-panel="progress">
                    <div class="st-c-chart-head">Average total reward over the last ${WINDOW} episodes</div>
                    <div class="st-c-chart"></div>
                    <dl class="st-c-stats"></dl>
                  </div>
                </div>
              </div>
            </div>`;
          const $ = (s) => el.querySelector(s);
          const table = qTable($(".st-c-table"), A);
          const gear = $(".st-c-gear"), pop = $(".st-c-pop");
          let tab = "q", shown = -1;

          function showTab(t) {
            tab = t;
            el.querySelectorAll("[data-tab]").forEach((b) => b.setAttribute("aria-selected", b.dataset.tab === t));
            el.querySelectorAll("[data-panel]").forEach((p) => (p.hidden = p.dataset.panel !== t));
            draw({ follow: true });
          }

          function draw({ follow = false } = {}) {
            $(".st-c-board").innerHTML = gameSvg(A.g, "st-game");
            $(".st-status").innerHTML = statusHtml(A);
            const s = A.stats();
            $(".st-c-info").innerHTML = `${A.history.length} episodes · ε ${A.epsilon().toFixed(2)}${s.n ? ` · <b>${s.won}% won</b>` : ""}`;
            $(".st-c-count").textContent = A.Q.size;
            if (tab === "q") table.update({ follow });
            const changed = A.history.length !== shown;
            if (changed || tab === "progress") {
              $(".st-c-stats").innerHTML = `
                <dt>episodes</dt><dd>${A.history.length}</dd>
                <dt>ε now</dt><dd>${A.epsilon().toFixed(2)}</dd>
                <dt>won, last 100</dt><dd>${s.n ? `${s.won}%` : "–"}</dd>
                <dt>final length, last 100</dt><dd>${s.n ? s.length.toFixed(1) : "–"}</dd>`;
            }
            if (changed) {
              shown = A.history.length;
              $(".st-c-chart").innerHTML = chartSvg(A.history);
              syncModel(model, A);
            }
          }

          const setPop = (open) => { pop.hidden = !open; gear.setAttribute("aria-expanded", open); };
          gear.addEventListener("click", () => setPop(pop.hidden));
          el.addEventListener("click", (e) => { if (!pop.hidden && !$(".st-c-gearwrap").contains(e.target)) setPop(false); });
          el.addEventListener("keydown", (e) => { if (e.key === "Escape") setPop(false); });
          el.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => showTab(b.dataset.tab)));
          bindSliders(el, model, params, () => draw());
          const stop = bindControls(el, A, draw);
          showTab("q");
          return stop;
        }
        export default { render };
        """

        _css = """
        .st { font-family: system-ui, sans-serif; }
        .st button { font: inherit; font-size: 13px; padding: 5px 10px; border-radius: 8px;
                     border: 1px solid #8886; background: transparent; color: inherit; cursor: pointer; }
        .st button:hover { background: #8882; }
        .st .st-primary { background: #5670d8; border-color: #5670d8; color: #fff; }
        .st .st-primary:hover { background: #4a62c4; }
        .st-bar { display: flex; gap: 6px; flex-wrap: wrap; }
        .st-status { font-size: 14px; font-variant-numeric: tabular-nums; min-height: 1.4em; }
        .st-game { width: 100%; height: 100%; display: block; }

        .st-slider { display: grid; grid-template-columns: 7.5em 1fr 3.5ch; align-items: center;
                     gap: 10px; font-size: 13px; }
        .st-slider-label small { display: block; font-size: 12px; opacity: 0.6; }
        .st-slider input { width: 100%; margin: 0; accent-color: #5670d8; }
        .st-slider output { font-variant-numeric: tabular-nums; font-weight: 600; text-align: right; }

        .st-svg { width: 100%; height: auto; display: block; overflow: visible; }
        .st-svg .grid { stroke: currentColor; stroke-opacity: 0.1; }
        .st-svg .zero { stroke: currentColor; stroke-opacity: 0.4; }
        .st-svg .best { stroke: #16a34a; stroke-dasharray: 4 3; stroke-opacity: 0.8; }
        .st-svg .line { fill: none; stroke: #5670d8; stroke-width: 2; stroke-linejoin: round; }
        .st-svg .tick { fill: currentColor; font-size: 10px; text-anchor: end; dominant-baseline: middle; opacity: 0.55; }
        .st-svg .empty { fill: currentColor; font-size: 12px; text-anchor: middle; opacity: 0.5; }

        .qt { font-variant-numeric: tabular-nums; min-width: 270px; }
        .qt-row { display: grid; grid-template-columns: 48px repeat(3, 1fr); gap: 5px;
                  align-items: center; height: 46px; box-sizing: border-box; padding: 3px 0; }
        .qt-headrow { height: auto; padding: 0 10px 6px 0; font-size: 12px; opacity: 0.65;
                      text-align: center; border-bottom: 1px solid #8883; }
        .qt-scroll { overflow-y: auto; height: var(--qt-height, 400px); padding-right: 6px;
                     overscroll-behavior: contain; }
        .qt-inner { position: relative; }
        .qt-inner .qt-row { position: absolute; left: 0; right: 0; }
        .qt-state { height: 40px; display: flex; align-items: center; justify-content: center;
                    border: 1px solid #8884; border-radius: 8px; background: #8881; }
        .qt-pic { width: 34px; height: 34px; display: block; }
        .qt-v { height: 40px; display: flex; align-items: center; justify-content: center;
                border: 1px solid #8884; border-radius: 8px; font-size: 14px; box-sizing: border-box; }
        .qt-v.best { font-weight: 700; }
        /* Inset outlines: the scroll box would clip anything drawn outside a cell. */
        .qt-row.current .qt-state { box-shadow: inset 0 0 0 2px #6b8afd; border-color: transparent; }
        .qt-v.flash { animation: qt-flash 0.9s ease-out both; }
        @keyframes qt-flash { from { box-shadow: inset 0 0 0 3px #e0b020; } to { box-shadow: inset 0 0 0 3px transparent; } }

        .st-c { display: flex; flex-direction: column; gap: 16px; max-width: 640px; margin: 0 auto; }
        .st-c-toolbar { display: flex; align-items: center; gap: 12px; flex-wrap: wrap;
                        padding: 8px 10px; border: 1px solid #8884; border-radius: 12px; }
        .st-c-toolbar .st-bar button { min-width: 34px; }
        .st-c-info { flex: 1; font-size: 13px; opacity: 0.8; font-variant-numeric: tabular-nums;
                     white-space: nowrap; }
        .st-c-gearwrap { position: relative; }
        .st-c-pop { position: absolute; right: 0; top: calc(100% + 8px); z-index: 10; width: 300px;
                    display: flex; flex-direction: column; gap: 8px; padding: 14px;
                    border: 1px solid #8885; border-radius: 12px;
                    background: var(--background, #fff); box-shadow: 0 8px 24px #0003; }
        .st-c-pop[hidden] { display: none; }
        .st-c-main { display: flex; gap: 28px; align-items: center; justify-content: center; flex-wrap: wrap; }
        .st-c-game { flex: 0 0 220px; display: flex; flex-direction: column; gap: 8px; }
        .st-c-board { width: 220px; height: 220px; }
        .st-c-game .st-status { min-height: 2.8em; }  /* room for a wrapped end-of-episode line */
        .st-c-tablewrap { flex: 1 1 300px; max-width: 360px; --qt-height: 320px; }
        .st-c-tabs { display: flex; gap: 2px; border-bottom: 1px solid #8884; margin-bottom: 10px; }
        .st .st-c-tabs button { border: none; border-radius: 0; padding: 6px 12px;
                                border-bottom: 2px solid transparent; margin-bottom: -1px; opacity: 0.65; }
        .st .st-c-tabs button:hover { background: transparent; opacity: 1; }
        .st .st-c-tabs button[aria-selected="true"] { border-bottom-color: #5670d8; opacity: 1; font-weight: 600; }
        .st-c-count { font-size: 11px; font-weight: 600; padding: 1px 6px; border-radius: 99px;
                      background: #8882; margin-left: 2px; font-variant-numeric: tabular-nums; }
        .st-c-panel[hidden] { display: none; }
        .st-c-chart-head { font-size: 12px; opacity: 0.75; margin-bottom: 4px; }
        .st-c-stats { display: grid; grid-template-columns: 1fr auto; gap: 6px 16px; margin: 16px 0 0;
                      font-size: 14px; font-variant-numeric: tabular-nums; }
        .st-c-stats dt { opacity: 0.65; }
        .st-c-stats dd { margin: 0; font-weight: 600; text-align: right; }
        """

    return (SnakeTrainer,)


@app.cell(hide_code=True)
def _(SnakeTrainer, mo):
    snake_trainer = mo.ui.anywidget(SnakeTrainer())
    snake_trainer
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## When Tables Break

    For representing our grid, we're using a 2D array, where each cell can be either 0, 1, 2, or 3. That's 1,629 possible board arrays. What happens if we add just one more row and column? The number jumps to 84,600.
    """)
    return


@app.cell(hide_code=True)
def _(anywidget, snake_js, traitlets):
    class SnakeFigure(anywidget.AnyWidget):
        """Static figures for "When Tables Break", drawn with the same board
        pictures as the game. `kind` is "sizes", "coverage", "unrelated",
        "features" or "qfunction"; `data` holds the numbers for the first two.
        """

        kind = traitlets.Unicode("sizes").tag(sync=True)
        data = traitlets.Dict().tag(sync=True)

        _esm = snake_js + """
        // Static figures for "When Tables Break". `kind` picks the figure; `data`
        // carries the numbers computed offline (see the Python cell).
        const nf = (v) => v.toLocaleString("en-US");
        const LEFT_OF = { up: "left", left: "down", down: "right", right: "up" };
        const RIGHT_OF = { up: "right", right: "down", down: "left", left: "up" };
        const ACTION_LABELS = ["↰ left", "↑ forward", "↱ right"];
        const QCOL = (v) => v > 0 ? `rgba(22, 163, 74, ${Math.min(1, v / 10) * 0.45})` : `rgba(220, 38, 38, ${Math.min(1, -v / 10) * 0.45})`;

        // An empty n x n board, drawn at a fixed cell size so bigger boards look bigger.
        function gridSvg(n, cell = 13) {
          const s = n * cell, rects = [];
          for (let r = 0; r < n; r++)
            for (let c = 0; c < n; c++)
              rects.push(`<rect x="${c * cell + 1}" y="${r * cell + 1}" width="${cell - 2}" height="${cell - 2}" rx="2.5"/>`);
          return `<svg viewBox="0 0 ${s} ${s}" width="${s}" height="${s}" class="sf-grid" aria-hidden="true">${rects.join("")}</svg>`;
        }

        function sizesFigure({ rows }) {
          return `
            <table class="sf-sizes">
              <thead><tr><th>board</th><th>possible states</th>
                <th>Q-table entries<small>states × 3 actions</small></th><th>growth</th></tr></thead>
              <tbody>${rows.map(({ n, states }, i) => `
                <tr>
                  <td><div class="sf-board">${gridSvg(n)}<span>${n}×${n}</span></div></td>
                  <td>${nf(states)}</td>
                  <td>${nf(states * 3)}</td>
                  <td class="sf-growth">${i ? `×${Math.round(states / rows[i - 1].states)}` : "–"}</td>
                </tr>`).join("")}
              </tbody>
            </table>`;
        }

        const SERIES_COLORS = ["#5670d8", "#e0a020", "#dc2626"];

        // How often a step lands on a state never seen before, per board size.
        function coverageFigure({ series, per, episodes }) {
          const W = 560, H = 230, L = 44, R = 12, T = 12, B = 34, hi = 0.6;
          const x = (e) => L + (e / episodes) * (W - L - R);
          const y = (v) => T + (1 - v / hi) * (H - T - B);
          const yt = [0, 0.2, 0.4, 0.6].map((v) => `
            <line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="${v ? "grid" : "zero"}"/>
            <text x="${L - 6}" y="${y(v)}" class="ytick">${v * 100}%</text>`).join("");
          const xt = [0, 1000, 2000, 3000, 4000, 5000].map((e) =>
            `<text x="${x(e)}" y="${H - B + 16}" class="xtick">${nf(e)}</text>`).join("");
          const lines = series.map((s, k) => `<polyline class="line" stroke="${SERIES_COLORS[k]}"
            points="${s.newShare.map((v, i) => `${x((i + 0.5) * per).toFixed(1)},${y(v).toFixed(1)}`).join(" ")}"/>`).join("");
          return `
            <div class="sf-cover">
              <div class="sf-cover-title">Share of steps that land on a state the agent has never seen</div>
              <svg viewBox="0 0 ${W} ${H}" class="sf-chart" role="img" aria-label="New-state share during training">
                ${yt}${xt}${lines}
                <text x="${W - R}" y="${H - 2}" class="xlabel">episode</text>
              </svg>
              <ul class="sf-legend">${series.map((s, k) => `
                <li><i style="background:${SERIES_COLORS[k]}"></i><b>${s.n}×${s.n}</b>
                  visited ${nf(s.seen)} of ${nf(s.total)} states
                  <span>(${(100 * s.seen / s.total).toPrecision(2)}%)</span></li>`).join("")}
              </ul>
            </div>`;
        }

        // The six yes/no questions, relative to where the snake is heading.
        function features(g) {
          const head = g.snake[0], cells = { ahead: g.dir, left: LEFT_OF[g.dir], right: RIGHT_OF[g.dir] };
          const out = [];
          for (const [name, dir] of Object.entries(cells)) {
            const [dr, dc] = DIRS[dir], next = [head[0] + dr, head[1] + dc];
            const wall = next[0] < 0 || next[0] >= N || next[1] < 0 || next[1] >= N;
            out.push({ label: `danger ${name}`, on: wall || g.snake.some((p) => same(p, next)) });
          }
          for (const [name, dir] of Object.entries(cells)) {
            const [dr, dc] = DIRS[dir];
            out.push({ label: `food ${name}`, on: (g.food[0] - head[0]) * dr + (g.food[1] - head[1]) * dc > 0 });
          }
          return out;
        }

        // One Q-table row: the state's picture (or code) and its three values.
        function qRow(stateHtml, vals, note = "") {
          return `<div class="sf-qrow">
            <span class="sf-qrow-state">${stateHtml}</span>
            ${vals.map((v) => `<span class="sf-qrow-v" style="background:${v ? QCOL(v) : "transparent"}">${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}</span>`).join("")}
            ${note ? `<span class="sf-qrow-note">${note}</span>` : ""}
          </div>`;
        }
        const qHead = `<div class="sf-qrow sf-qrow-head"><span></span>${ACTION_LABELS.map((a) => `<span>${a.split(" ")[0]}</span>`).join("")}</div>`;

        // Two boards that differ only in the tail, and what was learned in the first.
        const PAIR = [
          { snake: [[1, 1], [1, 0]], dir: "right", food: [0, 2] },
          { snake: [[1, 1], [1, 0], [0, 0]], dir: "right", food: [0, 2] },
        ];
        const LEARNED = [2.1, -0.4, 0.6];
        const pairPics = () => `<div class="sf-feat-boards">${PAIR.map((b) => gameSvg(b, "sf-pic")).join("")}</div>`;

        // State = the board: the two boards are two unrelated rows.
        function unrelatedFigure() {
          return `
            <div class="sf-panel">
              <div class="sf-panel-title">State = the board<small>2 boards → 2 unrelated rows</small></div>
              <div class="sf-pair">
                ${pairPics()}
                <div class="sf-rows">
                  ${qHead}
                  ${qRow(arraySvg(boardArray(PAIR[0]), "sf-rowpic"), LEARNED)}
                  <div class="sf-neq" title="Unrelated rows">≠<small>nothing carries over</small></div>
                  ${qRow(arraySvg(boardArray(PAIR[1]), "sf-rowpic"), [0, 0, 0], "never visited")}
                </div>
              </div>
            </div>`;
        }

        // State = six yes/no features: the same two boards share one row.
        function featuresFigure() {
          const f = features(PAIR[0]);
          return `
            <div class="sf-panel">
              <div class="sf-panel-title">State = 6 features<small>2 boards → 1 shared row</small></div>
              <div class="sf-pair">
                ${pairPics()}
                <svg viewBox="0 0 60 200" class="sf-merge" aria-hidden="true">
                  <path d="M2 50 C 30 50, 30 100, 56 100 M2 150 C 30 150, 30 100, 56 100"/>
                  <path d="M50 94 L57 100 L50 106" class="head"/>
                </svg>
                <div class="sf-feat-card">
                  <div class="sf-feat-title">What the agent sees</div>
                  ${f.map(({ label, on }) => `
                    <div class="sf-f"><span>${label}</span><b class="${on ? "yes" : "no"}">${on ? "yes" : "no"}</b></div>`).join("")}
                  <div class="sf-shared">
                    ${qHead}
                    ${qRow(`<span class="sf-bits">${f.map(({ on }) => +on).join("")}</span>`, LEARNED)}
                  </div>
                </div>
              </div>
            </div>`;
        }

        function qfunctionFigure() {
          // Heading right along the right wall, food just above the head: left eats,
          // forward hits the wall, right is safe. Values learned by the trainer above.
          const arr = [0, 0, 1, 0, 3, 2, 0, 0, 0], vals = [3.1, -10, 2.0];
          const state = arraySvg(arr, "sf-state");
          const out = `<div class="sf-qvals">${ACTION_LABELS.map((a, i) => `
            <div class="sf-qv" style="background:${QCOL(vals[i])}"><span>${a}</span><b>${vals[i] > 0 ? "+" : "−"}${Math.abs(vals[i]).toFixed(1)}</b></div>`).join("")}
          </div>`;
          const arrow = `<span class="sf-arrow">→</span>`;
          // A stack of rows, one of them picked out.
          const table = `<svg viewBox="0 0 120 96" class="sf-mid" aria-hidden="true">
            ${Array.from({ length: 7 }, (_, i) => `<rect x="4" y="${4 + i * 13}" width="112" height="10" rx="3"
              class="${i === 3 ? "hit" : "rowbox"}"/>`).join("")}</svg>`;
          // A small network: 9 inputs, 5 hidden units, 3 outputs.
          const layer = (n, xPos) => Array.from({ length: n }, (_, i) => [xPos, 48 + (i - (n - 1) / 2) * 10]);
          const ins = layer(9, 10), hid = layer(5, 60), outs = layer(3, 110);
          const edges = (a, b) => a.flatMap(([x1, y1]) => b.map(([x2, y2]) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`)).join("");
          const nodes = (pts) => pts.map(([cx, cy]) => `<circle cx="${cx}" cy="${cy}" r="3.6"/>`).join("");
          const net = `<svg viewBox="0 0 120 96" class="sf-mid sf-net" aria-hidden="true">
            <g class="edges">${edges(ins, hid)}${edges(hid, outs)}</g><g class="nodes">${nodes(ins)}${nodes(hid)}${nodes(outs)}</g></svg>`;
          return `
            <div class="sf-qf">
              <div class="sf-qf-row">
                <div class="sf-qf-name">Q-table</div>
                ${state}${arrow}
                <div class="sf-qf-mid">${table}<small>look up this state's row: one stored row per state, an unseen state has none</small></div>
                ${arrow}${out}
              </div>
              <div class="sf-qf-row">
                <div class="sf-qf-name">Q-function</div>
                ${state}${arrow}
                <div class="sf-qf-mid">${net}<small>compute the values from the 9 numbers: similar states get similar values</small></div>
                ${arrow}${out}
              </div>
            </div>`;
        }

        const FIGURES = { sizes: sizesFigure, coverage: coverageFigure, unrelated: unrelatedFigure,
                          features: featuresFigure, qfunction: qfunctionFigure };

        function render({ model, el }) {
          el.innerHTML = `<div class="sf">${FIGURES[model.get("kind")](model.get("data"))}</div>`;
        }
        export default { render };
        """

        _css = """
        .sf { font-family: system-ui, sans-serif; font-size: 14px; display: flex; justify-content: center; }

        .sf-sizes { border-collapse: collapse; font-variant-numeric: tabular-nums; }
        .sf-sizes th { font-size: 13px; font-weight: 500; opacity: 0.7; text-align: right;
                       padding: 0 16px 8px; vertical-align: bottom; border-bottom: 1px solid #8884; }
        .sf-sizes th:first-child { text-align: left; padding-left: 0; }
        .sf-sizes th small { display: block; font-size: 11px; opacity: 0.8; }
        .sf-sizes td { text-align: right; padding: 10px 16px; border-bottom: 1px solid #8882; font-size: 15px; }
        .sf-sizes td:first-child { padding-left: 0; }
        .sf-board { display: flex; align-items: center; gap: 10px; }
        .sf-board span { font-weight: 600; }
        .sf-grid rect { fill: currentColor; fill-opacity: 0.07; stroke: currentColor; stroke-opacity: 0.3; }
        .sf-growth { font-weight: 600; color: #dc2626; }

        .sf-cover { width: 100%; max-width: 560px; }
        .sf-cover-title { font-size: 13px; opacity: 0.75; margin-bottom: 4px; }
        .sf-chart { width: 100%; height: auto; display: block; overflow: visible; }
        .sf-chart .grid { stroke: currentColor; stroke-opacity: 0.1; }
        .sf-chart .zero { stroke: currentColor; stroke-opacity: 0.4; }
        .sf-chart .line { fill: none; stroke-width: 2; stroke-linejoin: round; }
        .sf-chart text { fill: currentColor; font-size: 11px; opacity: 0.6; }
        .sf-chart .ytick { text-anchor: end; dominant-baseline: middle; }
        .sf-chart .xtick { text-anchor: middle; }
        .sf-chart .xlabel { text-anchor: end; }
        .sf-legend { list-style: none; margin: 8px 0 0; padding: 0 0 0 44px; display: flex; flex-direction: column;
                     gap: 3px; font-size: 13px; font-variant-numeric: tabular-nums; }
        .sf-legend i { display: inline-block; width: 12px; height: 3px; border-radius: 2px;
                       vertical-align: middle; margin-right: 8px; }
        .sf-legend span { opacity: 0.6; }

        .sf-panel { display: flex; flex-direction: column; gap: 12px; }
        .sf-panel-title { font-weight: 600; }
        .sf-panel-title small { display: block; font-weight: 400; font-size: 13px; opacity: 0.65; }
        .sf-pair { display: flex; align-items: center; gap: 10px; }
        .sf-feat-boards { display: flex; flex-direction: column; gap: 16px; }
        .sf-pic { width: 88px; height: 88px; display: block; }
        .sf-merge { width: 40px; height: 190px; flex: none; }
        .sf-merge path { fill: none; stroke: currentColor; stroke-opacity: 0.45; stroke-width: 2; }

        .sf-rows { display: flex; flex-direction: column; gap: 4px; }
        .sf-qrow { display: grid; grid-template-columns: 46px repeat(3, 48px) auto; gap: 4px;
                   align-items: center; font-variant-numeric: tabular-nums; }
        .sf-qrow-head { font-size: 12px; opacity: 0.6; text-align: center; }
        .sf-qrow-state { height: 42px; display: flex; align-items: center; justify-content: center;
                         border: 1px solid #8884; border-radius: 8px; background: #8881; }
        .sf-rowpic { width: 34px; height: 34px; display: block; }
        .sf-qrow-v { height: 42px; display: flex; align-items: center; justify-content: center;
                     border: 1px solid #8884; border-radius: 8px; font-size: 13px; box-sizing: border-box; }
        .sf-qrow-note { font-size: 12px; opacity: 0.6; padding-left: 4px; white-space: nowrap; }
        .sf-neq { display: flex; align-items: center; gap: 8px; padding-left: 10px; height: 34px;
                  font-size: 22px; font-weight: 600; color: #dc2626; }
        .sf-neq small { font-size: 12px; font-weight: 400; color: inherit; opacity: 0.85; }

        .sf-feat-card { border: 1px solid #8884; border-radius: 12px; padding: 12px 14px; min-width: 190px;
                        display: flex; flex-direction: column; gap: 4px; }
        .sf-feat-title { font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; opacity: 0.6;
                         margin-bottom: 4px; }
        .sf-f { display: flex; justify-content: space-between; gap: 16px; }
        .sf-f b { font-size: 12px; padding: 1px 8px; border-radius: 99px; }
        .sf-f b.yes { background: #16a34a26; color: #16a34a; }
        .sf-f b.no { background: #8882; opacity: 0.7; font-weight: 500; }
        .sf-shared { margin-top: 8px; padding-top: 8px; border-top: 1px solid #8883;
                     display: flex; flex-direction: column; gap: 4px; }
        .sf-shared .sf-qrow { grid-template-columns: 62px repeat(3, 42px); }
        .sf-bits { font: 600 12px ui-monospace, "SF Mono", Menlo, monospace; letter-spacing: 0.05em; }

        .sf-qf { display: flex; flex-direction: column; gap: 18px; }
        .sf-qf-row { display: flex; align-items: center; gap: 10px; }
        .sf-qf-name { width: 84px; font-weight: 600; font-size: 13px; }
        .sf-state { width: 64px; height: 64px; display: block; flex: none; }
        .sf-arrow { opacity: 0.45; font-size: 18px; }
        .sf-qf-mid { width: 170px; display: flex; flex-direction: column; align-items: center; gap: 4px; }
        .sf-qf-mid small { font-size: 11px; opacity: 0.65; text-align: center; line-height: 1.3; }
        .sf-mid { width: 110px; height: 88px; display: block; }
        .sf-mid .rowbox { fill: currentColor; fill-opacity: 0.08; stroke: currentColor; stroke-opacity: 0.25; }
        .sf-mid .hit { fill: #6b8afd; fill-opacity: 0.35; stroke: #5670d8; }
        .sf-net .edges line { stroke: currentColor; stroke-opacity: 0.18; stroke-width: 0.6; }
        .sf-net .nodes circle { fill: #7d97fd; stroke: #5670d8; stroke-width: 0.8; }
        .sf-qvals { display: flex; flex-direction: column; gap: 4px; }
        .sf-qv { display: flex; justify-content: space-between; gap: 12px; min-width: 120px; padding: 3px 10px;
                 border: 1px solid #8884; border-radius: 8px; font-size: 13px; font-variant-numeric: tabular-nums; }
        .sf-qv span { opacity: 0.75; }
        """

    # Distinct board arrays (head, body cells, food). The array doesn't record
    # the order of the body, so every snake covering the same cells with the
    # same head is one state. Counted exactly by growing every possible snake
    # one cell at a time.
    board_states = [
        {"n": 3, "states": 1_629},
        {"n": 4, "states": 84_600},
        {"n": 5, "states": 8_689_737},
    ]

    # The trainer's agent (same state, actions, rewards, gamma 0.9, alpha 0.3,
    # epsilon 1 -> 0.05 with decay 0.995) trained for 5,000 episodes on each
    # board size, with up to 50 steps per episode on 3x3 (scaled with the board
    # area). `new_share` is the share of steps, per 100 episodes, that landed
    # on a state the agent had never been in; `seen` is how many states it
    # visited in total.
    coverage_runs = [
        {
            "n": 3,
            "seen": 1_492,
            "total": 1_629,
            "newShare": [0.337, 0.175, 0.177, 0.171, 0.16, 0.126, 0.121, 0.075, 0.064, 0.063, 0.062, 0.051, 0.042, 0.045, 0.037, 0.027, 0.027, 0.022, 0.019, 0.015, 0.006, 0.012, 0.006, 0.004, 0.006, 0.004, 0.006, 0.004, 0.005, 0.002, 0.002, 0.002, 0.002, 0.002, 0.002, 0.001, 0.001, 0.001, 0.002, 0.001, 0.002, 0.002, 0, 0.001, 0, 0.002, 0.001, 0.001, 0.001, 0],
        },
        {
            "n": 4,
            "seen": 7_143,
            "total": 84_600,
            "newShare": [0.437, 0.36, 0.251, 0.281, 0.239, 0.218, 0.223, 0.174, 0.185, 0.178, 0.183, 0.144, 0.166, 0.18, 0.159, 0.139, 0.096, 0.125, 0.127, 0.115, 0.099, 0.124, 0.104, 0.093, 0.096, 0.079, 0.085, 0.113, 0.075, 0.081, 0.091, 0.087, 0.093, 0.082, 0.087, 0.073, 0.091, 0.091, 0.063, 0.082, 0.08, 0.076, 0.079, 0.051, 0.081, 0.082, 0.061, 0.067, 0.072, 0.063],
        },
        {
            "n": 5,
            "seen": 11_144,
            "total": 8_689_737,
            "newShare": [0.531, 0.337, 0.376, 0.34, 0.269, 0.229, 0.287, 0.283, 0.229, 0.225, 0.228, 0.228, 0.214, 0.195, 0.166, 0.23, 0.194, 0.17, 0.174, 0.174, 0.186, 0.188, 0.173, 0.147, 0.167, 0.158, 0.15, 0.161, 0.137, 0.144, 0.155, 0.159, 0.146, 0.137, 0.13, 0.155, 0.11, 0.129, 0.126, 0.094, 0.126, 0.154, 0.114, 0.108, 0.122, 0.118, 0.109, 0.086, 0.104, 0.095],
        },
    ]
    return SnakeFigure, board_states, coverage_runs


@app.cell(hide_code=True)
def _(SnakeFigure, board_states, mo):
    mo.ui.anywidget(SnakeFigure(kind="sizes", data={"rows": board_states}))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    A 3x3 board gives a table small enough to store and inspect. Each extra row and column multiplies the state count by 50–100 (×52 from 3x3 to 4x4, ×103 from 4x4 to 5x5).

    This causes the following issues:

    - **Coverage**: training only fills in the rows the agent actually visits. A row never visited is still 0, so it gives no advice. As the table grows, a larger and larger share of situations is met for the first time with nothing to go on.
    """)
    return


@app.cell(hide_code=True)
def _(SnakeFigure, coverage_runs, mo):
    mo.ui.anywidget(
        SnakeFigure(kind="coverage", data={"series": coverage_runs, "per": 100, "episodes": 5000})
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - **No generalisation**: two boards that differ by one cell of the snake's tail look the same to us, but to the table they are two unrelated rows, and what was learned in one says nothing about the other.
    """)
    return


@app.cell(hide_code=True)
def _(SnakeFigure, mo):
    mo.ui.anywidget(SnakeFigure(kind="unrelated"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - **Missing information**: the board doesn't show which way the snake is heading. A snake of length 1 looks the same whether it's facing up or right, and when two body cells touch the head, the board doesn't say which one is the neck. Since the actions are relative, "go forward" from the same row of the table sometimes means up and sometimes means right, so that entry averages the results of different moves and never settles. This is one of the reasons the trainer above rarely fills the whole board.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    One workaround is to hand-pick a few yes/no features, such as danger ahead and food to the left, and use those as the state. That shrinks the table, but it only works if you already know which details matter.
    """)
    return


@app.cell(hide_code=True)
def _(SnakeFigure, mo):
    mo.ui.anywidget(SnakeFigure(kind="features"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The alternative is to replace the table with a function that takes the state as input and returns a Q-value for each action, and that gives similar answers for similar states. Unlike the table, such a function can use what it learned on one board to give a sensible answer for a board that differs by a single cell. That is what a neural network does, and swapping it in for the table is the idea behind Deep Q-Networks (DQN).
    """)
    return


@app.cell(hide_code=True)
def _(SnakeFigure, mo):
    mo.ui.anywidget(SnakeFigure(kind="qfunction"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Conclusion

    We built Q-learning from scratch: a table of Q-values, filled in one step at a time by nudging each entry towards a target from the Bellman equation. On a small corridor that's enough to find the best route, and on a 3x3 Snake board it can even learn to win. But the table grows explosively with the board, can't share what it learned between similar states, and only knows what its state shows it, which is why the next step is to replace it with a neural network.
    """)
    return


if __name__ == "__main__":
    app.run()
