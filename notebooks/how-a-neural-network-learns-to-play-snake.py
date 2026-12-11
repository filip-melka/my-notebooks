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
app = marimo.App(width="medium", html_head_file="head.html", app_title="How a Neural Network Learns to Play Snake")


@app.cell
def _():
    import marimo as mo
    import anywidget
    import traitlets

    return anywidget, mo, traitlets


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # How a Neural Network Learns to Play Snake

    In the <a href="../the-table-that-learns/" target="_blank" rel="noopener">last notebook</a>, we looked at Q-learning using Q-tables. At the end we mentioned three issues with storing the experiences in a table: coverage, lack of generalisation, and missing information (the board alone doesn't show which way the snake is heading). We hinted at a different approach called the **Deep Q-Network** (DQN), which is the topic of this notebook. By the end, you'll train one on Snake right here in your browser and watch it learn to chase apples.

    A DQN is Q-learning with the table replaced by a neural network. The network takes the state as input and returns one Q-value per action. Everything else from the last notebook carries over:

    - The Bellman target
    - The TD error
    - Epsilon-greedy exploration

    If these terms are new to you, start with the Q-learning basics in the <a href="../the-table-that-learns/" target="_blank" rel="noopener">last notebook</a>.

    By the end of this notebook, you'll be able to:

    - Describe how a Snake board becomes 112 numbers and how a network with 11,587 weights and biases turns them into 3 Q-values
    - Follow a single learning step from prediction to loss
    - Explain why DQN needs a replay buffer and a target network
    - Train a DQN on Snake in your browser and try out its settings

    ## Let's Play Snake
    """)
    return


@app.cell(hide_code=True)
def _():
    snake6_js = r"""
        // Snake on a 6x6 board, with the agent's three relative actions.
        const N = 6, MAX_HUNGRY = 100;
        const DIRS = { up: [-1, 0], right: [0, 1], down: [1, 0], left: [0, -1] };
        const CLOCKWISE = ["up", "right", "down", "left"];
        const ANGLE = { right: 0, down: 90, left: 180, up: -90 };
        const ACTIONS = ["left", "straight", "right"];
        const ACTION_NAME = { left: "turn left", straight: "go straight", right: "turn right" };
        const ACTION_ICON = { left: "↰", straight: "↑", right: "↱" };
        const REWARD = { eat: 10, die: -10, move: -0.1 };
        const same = (a, b) => a[0] === b[0] && a[1] === b[1];
        const cellIdx = ([r, c]) => r * N + c;
        const inside = ([r, c]) => r >= 0 && r < N && c >= 0 && c < N;
        const turn = (dir, action) =>
          CLOCKWISE[(CLOCKWISE.indexOf(dir) + { left: 3, straight: 0, right: 1 }[action]) % 4];
        const fmt = (x) => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(Number.isInteger(x) ? 0 : 1);

        function placeFood(snake) {
          const free = [];
          for (let r = 0; r < N; r++)
            for (let c = 0; c < N; c++)
              if (!snake.some((p) => same(p, [r, c]))) free.push([r, c]);
          return free.length ? free[Math.floor(Math.random() * free.length)] : null;
        }

        // The snake is a list of cells [row, col], head first. It starts with length 3, heading right.
        function newGame() {
          const snake = [[2, 2], [2, 1], [2, 0]];
          return { snake, food: placeFood(snake), dir: "right", steps: 0, hungry: 0,
                   total: 0, reward: 0, over: null, event: null, hit: null };
        }

        // A random position mid-game: a self-avoiding walk of `len` cells, plus food.
        function randomGame(len) {
          for (;;) {
            const snake = [[Math.floor(Math.random() * N), Math.floor(Math.random() * N)]];
            while (snake.length < len) {
              const tail = snake[snake.length - 1];
              const options = Object.values(DIRS).map(([dr, dc]) => [tail[0] + dr, tail[1] + dc])
                .filter((p) => inside(p) && !snake.some((q) => same(p, q)));
              if (!options.length) break;
              snake.push(options[Math.floor(Math.random() * options.length)]);
            }
            if (snake.length < len) continue;
            const [h, n] = snake;
            const dir = Object.keys(DIRS).find((d) => same(DIRS[d], [h[0] - n[0], h[1] - n[1]]));
            return { ...newGame(), snake, dir, food: placeFood(snake) };
          }
        }

        // What `action` would do, without changing g.
        function peek(g, action) {
          const dir = turn(g.dir, action), [dr, dc] = DIRS[dir];
          const next = [g.snake[0][0] + dr, g.snake[0][1] + dc];
          if (!inside(next)) return { dir, next, event: "wall" };
          const eats = g.food !== null && same(next, g.food);
          // The tail moves out of the way unless the snake grows, so stepping onto it is fine.
          const body = eats ? g.snake : g.snake.slice(0, -1);
          if (body.some((p) => same(p, next))) return { dir, next, event: "body" };
          return { dir, next, event: eats ? "eat" : "move", body };
        }

        // One step. `over` becomes "wall", "body", "starved" or "won" when the episode ends.
        function step(g, action) {
          if (g.over) return g;
          const { dir, next, event, body } = peek(g, action);
          g.steps += 1;
          g.dir = dir;
          g.event = event;
          if (event === "wall" || event === "body") {
            g.over = event; g.hit = next; g.reward = REWARD.die;
          } else {
            g.snake = [next, ...body];
            if (event === "eat") {
              g.reward = REWARD.eat; g.hungry = 0;
              g.food = placeFood(g.snake);
              if (!g.food) g.over = "won";
            } else {
              g.reward = REWARD.move; g.hungry += 1;
              if (g.hungry >= MAX_HUNGRY) g.over = "starved";
            }
          }
          g.total = Math.round((g.total + g.reward) * 10) / 10;
          return g;
        }

        // The network's input: head layer, body layer, food layer (36 each), then the heading.
        function layers(g) {
          const head = Array(N * N).fill(0), body = Array(N * N).fill(0), food = Array(N * N).fill(0);
          head[cellIdx(g.snake[0])] = 1;
          g.snake.slice(1).forEach((p) => (body[cellIdx(p)] = 1));
          if (g.food) food[cellIdx(g.food)] = 1;
          return { head, body, food, heading: CLOCKWISE.map((d) => (d === g.dir ? 1 : 0)) };
        }

        // Pictures. One cell is 100 units wide.
        const xyOf = ([r, c]) => [c * 100 + 50, r * 100 + 50];
        const appleSvg = ([x, y], s = 1) => `
          <g transform="translate(${x} ${y}) scale(${s})">
            <circle r="21" cy="4" fill="#e5484d"/>
            <path d="M0 -15 q1 -8 6 -12" fill="none" stroke="#6b4423" stroke-width="3.5" stroke-linecap="round"/>
            <path d="M3 -15 q9 -13 19 -6 q-9 10 -19 6z" fill="#30a46c"/>
            <ellipse rx="4.5" ry="6.5" cx="-9" cy="-3" fill="#fff" opacity="0.35"/>
          </g>`;
        const EYES = `<circle cx="9" cy="-13" r="8.5" fill="#fff"/><circle cx="9" cy="13" r="8.5" fill="#fff"/>
          <circle cx="12.5" cy="-13" r="4.2" fill="#1d2333"/><circle cx="12.5" cy="13" r="4.2" fill="#1d2333"/>`;

        // A still picture of a position; every cell carries data-i so it can be highlighted.
        function boardSvg(g, cls = "") {
          const cells = Array.from({ length: N * N }, (_, i) => {
            const r = Math.floor(i / N), c = i % N;
            return `<rect data-i="${i}" x="${c * 100 + 5}" y="${r * 100 + 5}" width="90" height="90" rx="14" class="nb-cell"/>`;
          }).join("");
          const pts = g.snake.map(xyOf);
          const d = "M" + pts.map((p) => p.join(" ")).join("L");
          return `
            <svg viewBox="0 0 ${N * 100} ${N * 100}" class="${cls}" role="img" aria-label="Snake board">
              ${cells}
              <g pointer-events="none">
                ${g.food ? appleSvg(xyOf(g.food)) : ""}
                <path d="${d}" fill="none" stroke="#5670d8" stroke-width="54" stroke-linecap="round" stroke-linejoin="round"/>
                <path d="${d}" fill="none" stroke="#7d97fd" stroke-width="44" stroke-linecap="round" stroke-linejoin="round"/>
                <g transform="translate(${pts[0].join(" ")}) rotate(${ANGLE[g.dir]})">
                  <circle r="30" fill="#6b8afd"/>${EYES}
                </g>
              </g>
            </svg>`;
        }
    """
    return (snake6_js,)


@app.cell(hide_code=True)
def _(anywidget, snake6_js, traitlets):
    class SnakeGame(anywidget.AnyWidget):
        """Turn-based snake on a 6x6 board with the agent's three actions
        (turn left, go straight, turn right) and the notebook's rewards.
        It reports the length, steps, total reward and outcome back to Python.
        """

        length = traitlets.Int(3).tag(sync=True)
        steps = traitlets.Int(0).tag(sync=True)
        total_reward = traitlets.Float(0.0).tag(sync=True)
        outcome = traitlets.Unicode("").tag(sync=True)  # "", "wall", "body", "starved" or "won"

        _esm = snake6_js + r"""
        const lerp = (a, b, e) => [a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e];
        const easeOut = (k) => 1 - (1 - k) ** 3;
        // Mid-move, each joint slides from where it was towards where it is now.
        const between = (prev, now, e) => now.map((p, i) => lerp(prev[Math.min(i, prev.length - 1)], p, e));
        // A head that nudges towards what it hit and springs back.
        const bump = (now, hit, k) => [lerp(now[0], hit, 0.3 * Math.sin(Math.PI * k)), ...now.slice(1)];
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
        const KEYS = { ArrowLeft: "left", a: "left", ArrowUp: "straight", w: "straight", ArrowRight: "right", d: "right" };
        const OUTCOME = {
          wall: "Hit the wall.", body: "Ran into its own body.",
          starved: `${MAX_HUNGRY} steps without food: the episode is over.`, won: "You filled the whole board!",
        };

        function render({ model, el }) {
          const S = 100, uid = Math.random().toString(36).slice(2, 8);
          const cells = [];
          for (let r = 0; r < N; r++)
            for (let c = 0; c < N; c++)
              cells.push(`<rect x="${c * S + 5}" y="${r * S + 5}" width="${S - 10}" height="${S - 10}" rx="14" class="sg-cell"/>`);
          el.innerHTML = `
            <div class="sg" tabindex="0" aria-label="Snake on a 6 by 6 board. Left and right arrow keys turn, up goes straight.">
              <div class="sg-score">
                <div><span class="sg-k">Length</span><b class="sg-len"></b></div>
                <div><span class="sg-k">Steps</span><b class="sg-steps"></b></div>
                <div><span class="sg-k">Total reward</span><b class="sg-total"></b></div>
                <div class="sg-hunger-box"><span class="sg-k">Steps without food</span>
                  <b class="sg-hungry"></b><i class="sg-hunger"><i></i></i></div>
              </div>
              <svg viewBox="0 0 ${N * S} ${N * S}" class="sg-board" aria-hidden="true">
                <defs>
                  <radialGradient id="sg-live-${uid}" cx="38%" cy="35%" r="70%">
                    <stop offset="0" stop-color="#8ea6ff"/><stop offset="0.6" stop-color="#6b8afd"/><stop offset="1" stop-color="#5670d8"/>
                  </radialGradient>
                  <radialGradient id="sg-dead-${uid}" cx="38%" cy="35%" r="70%">
                    <stop offset="0" stop-color="#c3c8d4"/><stop offset="1" stop-color="#8a90a0"/>
                  </radialGradient>
                </defs>
                ${cells.join("")}
                <g class="sg-food"><g class="sg-apple">${appleSvg([0, 0])}</g></g>
                <path class="sg-edge"/><path class="sg-body"/>
                <g class="sg-head">
                  <circle r="30" class="skull"/>
                  <g class="eyes">${EYES}</g>
                  <path class="xeyes" d="M4 -18l10 10M14 -18l-10 10M4 8l10 10M14 8l-10 10"/>
                </g>
                <text class="sg-pop" text-anchor="middle"></text>
              </svg>
              <div class="sg-bar">
                <div class="sg-pad">
                  ${ACTIONS.map((a) => `<button data-a="${a}"><span>${ACTION_ICON[a]}</span> ${ACTION_NAME[a]}</button>`).join("")}
                </div>
                <button class="sg-reset" title="Restart (R)">↺</button>
              </div>
              <div class="sg-status"></div>
            </div>`;

          const $ = (s) => el.querySelector(s);
          const root = $(".sg"), body = $(".sg-body"), edge = $(".sg-edge");
          const head = $(".sg-head"), skull = $(".skull"), food = $(".sg-food"), apple = $(".sg-apple");
          const pop = $(".sg-pop"), status = $(".sg-status");
          let g, cancel = () => {};

          function paint(cellPts) {
            const pts = cellPts.map(xyOf);
            const d = "M" + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L");
            body.setAttribute("d", d);
            edge.setAttribute("d", d);
            head.setAttribute("transform", `translate(${pts[0][0]} ${pts[0][1]}) rotate(${ANGLE[g.dir]})`);
          }

          function showReward() {
            const [x, y] = xyOf(g.snake[0]);
            pop.textContent = fmt(g.reward);
            pop.setAttribute("x", x);
            pop.setAttribute("y", y - 48);
            pop.setAttribute("class", `sg-pop ${g.reward > 0 ? "good" : g.reward <= -10 ? "bad" : "meh"}`);
            void pop.getBBox();
            pop.classList.add("go");
          }

          function update(newFood) {
            const dead = g.over === "wall" || g.over === "body";
            root.classList.toggle("dead", dead);
            root.classList.toggle("won", g.over === "won");
            skull.setAttribute("fill", `url(#sg-${dead ? "dead" : "live"}-${uid})`);
            food.style.display = g.food ? "" : "none";
            if (g.food) {
              const [x, y] = xyOf(g.food);
              food.setAttribute("transform", `translate(${x} ${y})`);
              if (newFood) { apple.classList.remove("pop"); void apple.getBBox(); apple.classList.add("pop"); }
            }
            el.querySelectorAll("[data-a]").forEach((b) => (b.disabled = !!g.over));
            $(".sg-len").textContent = g.snake.length;
            $(".sg-steps").textContent = g.steps;
            $(".sg-total").textContent = g.steps ? fmt(g.total) : "0";
            $(".sg-hungry").textContent = `${g.hungry}/${MAX_HUNGRY}`;
            $(".sg-hunger > i").style.width = `${(100 * g.hungry) / MAX_HUNGRY}%`;
            root.classList.toggle("hungry", g.hungry >= MAX_HUNGRY * 0.8);
            status.className = `sg-status ${g.over === "won" ? "win" : g.over ? "lose" : ""}`;
            status.textContent = g.over
              ? `${OUTCOME[g.over]} Press ↺ or R to play again.`
              : g.steps === 0
                ? "You have the agent's three actions. Keys: ← turn left, ↑ straight, → turn right."
                : `Last step: ${ACTION_NAME[g.last]}, reward ${fmt(g.reward)}.`;
            model.set("length", g.snake.length);
            model.set("steps", g.steps);
            model.set("total_reward", g.total);
            model.set("outcome", g.over || "");
            model.save_changes();
          }

          function reset() {
            cancel();
            g = newGame();
            pop.setAttribute("class", "sg-pop");
            paint(g.snake);
            update(true);
          }

          function play(action) {
            if (g.over) return;
            const before = g.snake;
            step(g, action);
            g.last = action;
            cancel();
            if (g.event === "wall" || g.event === "body") {
              const hit = g.hit;
              cancel = animate(320, (k) => paint(bump(g.snake, hit, k)));
            } else {
              const now = g.snake;
              cancel = animate(150, (k) => paint(between(before, now, easeOut(k))));
            }
            showReward();
            update(g.event === "eat");
          }

          el.querySelectorAll("[data-a]").forEach((b) =>
            b.addEventListener("click", () => { play(b.dataset.a); root.focus(); }));
          $(".sg-reset").addEventListener("click", () => { reset(); root.focus(); });
          root.addEventListener("keydown", (e) => {
            const a = KEYS[e.key] || KEYS[e.key.toLowerCase()];
            if (a) play(a);
            else if (e.key === "r" || e.key === "R" || (g.over && (e.key === "Enter" || e.key === " "))) reset();
            else return;
            e.preventDefault();
          });
          reset();
          return () => cancel();
        }
        export default { render };
        """
        _css = r"""
        .sg { display: flex; flex-direction: column; gap: 12px; max-width: 440px;
              margin: 0 auto; font-family: system-ui, sans-serif; outline: none; }
        .sg-score { display: grid; grid-template-columns: repeat(4, auto); gap: 10px; font-size: 13px; }
        .sg-score > div { display: flex; flex-direction: column; gap: 2px; }
        .sg-k { opacity: 0.65; font-size: 12px; white-space: nowrap; }
        .sg-score b { font-size: 18px; font-variant-numeric: tabular-nums; }
        .sg-hunger { display: block; height: 4px; border-radius: 2px; background: #8883; overflow: hidden; }
        .sg-hunger > i { display: block; height: 100%; width: 0; background: #6b8afd; transition: width 0.15s; }
        .sg.hungry .sg-hunger > i { background: #f59e0b; }
        .sg.hungry .sg-hungry { color: #d97706; }
        .sg-board { width: 100%; height: auto; display: block; overflow: visible; }
        .sg-cell { fill: #8881; stroke: #8884; stroke-width: 1.5; }
        .sg:focus-visible .sg-cell { stroke: #6b8afd88; }
        .sg-edge, .sg-body { fill: none; stroke-linecap: round; stroke-linejoin: round; }
        .sg-edge { stroke: #5670d8; stroke-width: 54; }
        .sg-body { stroke: #7d97fd; stroke-width: 44; }
        .sg.dead .sg-edge { stroke: #8a90a0; }
        .sg.dead .sg-body { stroke: #b4bac8; }
        .sg-head .xeyes { display: none; fill: none; stroke: #1d2333; stroke-width: 3.5; stroke-linecap: round; }
        .sg.dead .eyes { display: none; }
        .sg.dead .xeyes { display: inline; }
        .sg-apple { transform-box: fill-box; transform-origin: center; }
        .sg-apple.pop { animation: sg-pop 0.35s 0.1s ease-out both; }
        @keyframes sg-pop { from { transform: scale(0); } 70% { transform: scale(1.15); } to { transform: scale(1); } }
        .sg.won .sg-board { animation: sg-cheer 0.6s ease 2; }
        @keyframes sg-cheer { 50% { transform: scale(1.03); } }
        .sg-pop { font: 700 34px system-ui, sans-serif; opacity: 0; pointer-events: none;
                  paint-order: stroke; stroke: #fff; stroke-width: 6px; stroke-opacity: 0.85; }
        .sg-pop.good { fill: #16a34a; } .sg-pop.bad { fill: #dc2626; } .sg-pop.meh { fill: #8a90a0; font-size: 26px; }
        .sg-pop.go { animation: sg-float 0.9s ease-out; }
        @keyframes sg-float { from { opacity: 1; transform: translateY(0); }
                              to { opacity: 0; transform: translateY(-40px); } }

        .sg-bar { display: flex; align-items: center; gap: 8px; }
        .sg-pad { display: flex; gap: 6px; flex: 1; }
        .sg-bar button { font: inherit; font-size: 14px; padding: 7px 10px; border-radius: 8px;
                         border: 1px solid #8886; background: transparent; color: inherit; cursor: pointer;
                         white-space: nowrap; }
        .sg-pad button { flex: 1; }
        .sg-pad button span { font-size: 16px; }
        .sg-bar button:hover:not(:disabled) { background: #8882; }
        .sg-bar button:disabled { opacity: 0.4; cursor: default; }
        .sg-status { font-size: 14px; opacity: 0.8; min-height: 1.4em; }
        .sg-status.win { color: #16a34a; opacity: 1; font-weight: 600; }
        .sg-status.lose { color: #dc2626; opacity: 1; font-weight: 600; }
        @media (max-width: 420px) { .sg-score { grid-template-columns: repeat(2, auto); } }
        """

    return (SnakeGame,)


@app.cell(hide_code=True)
def _(SnakeGame, mo):
    snake_game = mo.ui.anywidget(SnakeGame())
    snake_game
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The agent will be the snake and the environment is the board. Each step the snake moves one cell. It grows when it eats food and dies if it hits a wall or its own body.

    Here are the main design decisions:

    - **State**: the entire board (three layers of 0s and 1s, one each for head, body, and food)
    - **Actions**: turn left, go straight, or turn right
    - **Rewards**: +10 for eating, −10 for dying, −0.1 for every other step (it makes circling forever worse than going after the food)
    - **Episode**: ends when the snake dies, or after 100 steps without eating

    The three layers each have the shape of the board. On a 6x6 board that is $3\cdot 6\cdot 6=108$ numbers.
    """)
    return


@app.cell(hide_code=True)
def _(anywidget, snake6_js, traitlets):
    class StateFigure(anywidget.AnyWidget):
        """Pictures of how a board becomes the network's input.
        kind="layers": the board split into head, body and food layers.
        kind="inputs": the 112 numbers going into the Q-network.
        kind="network": the Q-network's layers, with weight counts on hover.
        """

        kind = traitlets.Unicode("layers").tag(sync=True)

        _esm = snake6_js + r"""
        const LAYERS = [
          { key: "head", name: "Head", color: "#4a63d8" },
          { key: "body", name: "Body", color: "#7d97fd" },
          { key: "food", name: "Food", color: "#e5484d" },
        ];
        const HEADING_ICON = { up: "↑", right: "→", down: "↓", left: "←" };
        const rc = (i) => [Math.floor(i / N), i % N];

        function layerCard(L, values) {
          const cells = values.map((v, i) => `<span data-i="${i}" class="${v ? "on" : ""}">${v}</span>`).join("");
          return `<figure class="nf-card" style="--c:${L.color}">
              <figcaption><i></i>${L.name}</figcaption><div class="nf-grid">${cells}</div></figure>`;
        }

        // Hovering anything with data-i lights up every element with the same data-i.
        function linkHover(root, onCell) {
          const set = (i) => {
            root.querySelectorAll(".hl").forEach((e) => e.classList.remove("hl"));
            if (i !== null) root.querySelectorAll(`[data-i="${i}"]`).forEach((e) => e.classList.add("hl"));
            onCell(i === null ? null : +i);
          };
          root.addEventListener("mouseover", (e) => {
            const t = e.target.closest("[data-i]");
            set(t ? t.dataset.i : null);
          });
          root.addEventListener("mouseleave", () => set(null));
        }

        function renderLayers(el) {
          let g = randomGame(6);
          el.innerHTML = `<div class="nf"><div class="nf-body"></div>
            <div class="nf-foot"><span class="nf-hint"></span><button class="nf-new">↻ Another board</button></div></div>`;
          const root = el.querySelector(".nf"), hint = el.querySelector(".nf-hint");
          const HINT = "Hover a cell to find it in every layer.";
          function draw() {
            const L = layers(g);
            el.querySelector(".nf-body").innerHTML = `<div class="nf-row">
                <figure class="nf-card nf-board-card"><figcaption>The board</figcaption>${boardSvg(g, "nf-board")}</figure>
                <div class="nf-arrow">→</div>
                ${LAYERS.map((l) => layerCard(l, L[l.key])).join("")}
              </div>`;
            hint.textContent = HINT;
          }
          linkHover(root, (i) => {
            if (i === null) return (hint.textContent = HINT);
            const L = layers(g), [r, c] = rc(i);
            hint.textContent = `Row ${r}, column ${c}: head ${L.head[i]}, body ${L.body[i]}, food ${L.food[i]}.`;
          });
          el.querySelector(".nf-new").addEventListener("click", () => { g = randomGame(4 + Math.floor(Math.random() * 6)); draw(); });
          draw();
        }

        // The 112 inputs as one strip, then the network and its three outputs.
        function renderInputs(el) {
          let g = randomGame(5);
          const SQ = 7, GAP = 1, GROUP = 16, H = 30;
          const groups = [...LAYERS, { key: "heading", name: "Heading", color: "#f59e0b" }];
          // x position of every input along the strip, group by group.
          const xs = [], starts = [];
          let x = 0;
          groups.forEach((grp, k) => {
            starts.push(x);
            const n = grp.key === "heading" ? 4 : N * N;
            for (let j = 0; j < n; j++) { xs.push(x); x += SQ + GAP; }
            x += GROUP - GAP;
          });
          const W = x - GROUP + GAP;
          const boxX = W / 2 - 150, boxW = 300, boxY = 112, boxH = 52, outY = 216;
          const outX = [W / 2 - 250, W / 2, W / 2 + 250];

          el.innerHTML = `<div class="nf nf-inputs">
              <div class="nf-row">
                <figure class="nf-card nf-board-card"><figcaption>The board</figcaption><div class="nf-board-slot"></div></figure>
                <figure class="nf-card nf-heading-card" style="--c:#f59e0b"><figcaption><i></i>Heading</figcaption>
                  <div class="nf-heading"></div></figure>
                <div class="nf-explain"></div>
              </div>
              <svg viewBox="-4 -26 ${W + 8} ${outY + 54}" class="nf-strip" role="img"
                   aria-label="The 112 inputs going into the network"></svg>
              <div class="nf-foot">
                <div class="nf-pad">${ACTIONS.map((a) => `<button data-a="${a}">${ACTION_ICON[a]} ${ACTION_NAME[a]}</button>`).join("")}</div>
                <button class="nf-new">↻ Another board</button>
              </div>
              <div class="nf-hint"></div>
            </div>`;
          const root = el.querySelector(".nf"), svg = el.querySelector(".nf-strip"), hint = el.querySelector(".nf-hint");
          let note = "";

          function draw() {
            const L = layers(g);
            const values = [...L.head, ...L.body, ...L.food, ...L.heading];
            const ones = values.filter((v) => v).length;
            el.querySelector(".nf-board-slot").innerHTML = boardSvg(g, "nf-board");
            el.querySelector(".nf-heading").innerHTML = CLOCKWISE.map((d, k) =>
              `<span data-i="h${k}" class="${L.heading[k] ? "on" : ""}"><small>${HEADING_ICON[d]} ${d}</small>${L.heading[k]}</span>`).join("");
            el.querySelector(".nf-explain").innerHTML =
              `<p>The three layers are flattened row by row and joined end to end, with the four heading numbers at the end.</p>
               <p><b>${ones}</b> of the <b>112</b> numbers are 1s, the rest are 0s.</p>`;
            const sq = values.map((v, j) => {
              const k = j < 3 * N * N ? Math.floor(j / (N * N)) : 3;
              const id = k < 3 ? j % (N * N) : `h${j - 3 * N * N}`;
              return `<rect data-i="${id}" x="${xs[j]}" y="0" width="${SQ}" height="${H}" rx="1.5"
                        class="nf-sq ${v ? "on" : ""}" style="--c:${groups[k].color}"><title>input ${j}: ${v}</title></rect>`;
            }).join("");
            const labels = groups.map((grp, k) => {
              const n = grp.key === "heading" ? 4 : N * N, x0 = starts[k], x1 = x0 + n * (SQ + GAP) - GAP;
              return `<path d="M${x0} ${H + 6}v5H${x1}v-5" class="nf-brace"/>
                <text x="${(x0 + x1) / 2}" y="${H + 26}" class="nf-lbl" style="fill:${grp.color}">${grp.name} · ${n}</text>`;
            }).join("");
            const outs = ACTIONS.map((a, k) => `
                <path d="M${W / 2} ${boxY + boxH}C${W / 2} ${outY - 30} ${outX[k]} ${boxY + boxH + 10} ${outX[k]} ${outY - 22}" class="nf-wire"/>
                <rect x="${outX[k] - 105}" y="${outY - 22}" width="210" height="44" rx="22" class="nf-out"/>
                <text x="${outX[k]}" y="${outY + 6}" class="nf-out-t">Q(s, ${ACTION_ICON[a]} ${ACTION_NAME[a]}) = ?</text>`).join("");
            svg.innerHTML = `
              <text x="${W / 2}" y="-10" class="nf-top">112 numbers</text>
              ${sq}${labels}
              <path d="M0 ${H + 34}L${boxX} ${boxY}H${boxX + boxW}L${W} ${H + 34}" class="nf-funnel"/>
              <rect x="${boxX}" y="${boxY}" width="${boxW}" height="${boxH}" rx="12" class="nf-net"/>
              <text x="${W / 2}" y="${boxY + 33}" class="nf-net-t">Q-network</text>
              ${outs}`;
            hint.textContent = note || "Hover a cell or an input to see where it ends up. Take a step to watch the inputs change.";
          }

          linkHover(root, (i) => {
            if (i === null || Number.isNaN(i)) {
              const t = root.querySelector(".hl");
              if (t && String(t.dataset.i).startsWith("h")) {
                const k = +t.dataset.i.slice(1);
                hint.textContent = `Heading ${CLOCKWISE[k]} is input ${3 * N * N + k}.`;
              } else hint.textContent = note || "Hover a cell or an input to see where it ends up.";
              return;
            }
            const [r, c] = rc(i);
            hint.textContent = `Row ${r}, column ${c} is input ${i} (head), ${i + N * N} (body) and ${i + 2 * N * N} (food), counting from 0.`;
          });
          el.querySelectorAll("[data-a]").forEach((b) => b.addEventListener("click", () => {
            const p = peek(g, b.dataset.a);
            if (p.event === "wall" || p.event === "body") {
              note = `That would end the episode: the snake would hit ${p.event === "wall" ? "the wall" : "its own body"}.`;
            } else {
              step(g, b.dataset.a);
              note = "";
            }
            draw();
          }));
          el.querySelector(".nf-new").addEventListener("click", () => {
            g = randomGame(3 + Math.floor(Math.random() * 6)); note = ""; draw();
          });
          draw();
        }

        // The Q-network's four layers; hover a gap between two layers to count its weights.
        function renderNetwork(el) {
          const hx = [300, 470], ox = 640, mid = 170;
          const hy = [50, 90, 130, 210, 250, 290];
          const pills = LAYERS.map((l) => ({ ...l, n: N * N })).concat([{ key: "heading", name: "Heading", color: "#f59e0b", n: 4 }]);
          const py = [95, 145, 195, 245], oy = [110, 170, 230];
          const gaps = [
            { from: py.map((y) => [140, y]), to: hy.map((y) => [hx[0] - 14, y]),
              label: "7,232", text: "Layer 1: each of the 64 hidden numbers has a weight for each of the 112 inputs, plus a bias: 112 · 64 + 64 = 7,232." },
            { from: hy.map((y) => [hx[0] + 14, y]), to: hy.map((y) => [hx[1] - 14, y]),
              label: "4,160", text: "Layer 2: 64 inputs to each of 64 hidden numbers, plus a bias each: 64 · 64 + 64 = 4,160." },
            { from: hy.map((y) => [hx[1] + 14, y]), to: oy.map((y) => [ox - 14, y]),
              label: "?", text: "Layer 3: how many weights and biases are here? That's the question below." },
          ];
          const x0s = [140, hx[0] + 14, hx[1] + 14], x1s = [hx[0] - 14, hx[1] - 14, ox - 14];
          const gapSvg = gaps.map((g, k) => {
            const lines = g.from.flatMap(([a, b]) => g.to.map(([c, d]) =>
              `<path d="M${a} ${b}C${(a + c) / 2} ${b} ${(a + c) / 2} ${d} ${c} ${d}"/>`)).join("");
            return `<g class="nn-gap" data-g="${k}">
                <rect x="${x0s[k]}" y="20" width="${x1s[k] - x0s[k]}" height="300" class="nn-hit"/>
                <g class="nn-edges">${lines}</g>
                <text x="${(x0s[k] + x1s[k]) / 2}" y="22" class="nn-count">${g.label}</text>
              </g>`;
          }).join("");
          const hidden = hx.map((x) => hy.map((y) => `<circle cx="${x}" cy="${y}" r="13" class="nn-node"/>`).join("")
            + `<text x="${x}" y="${mid + 8}" class="nn-dots">⋮</text>`).join("");
          const inputs = pills.map((p, k) => `
              <rect x="30" y="${py[k] - 17}" width="110" height="34" rx="17" fill="${p.color}"/>
              <text x="85" y="${py[k] + 5}" class="nn-pill">${p.name} · ${p.n}</text>`).join("");
          const outs = ACTIONS.map((a, k) => `
              <circle cx="${ox}" cy="${oy[k]}" r="13" class="nn-node nn-outnode"/>
              <text x="${ox + 24}" y="${oy[k] + 5}" class="nn-olbl">Q(s, ${ACTION_ICON[a]} ${ACTION_NAME[a]})</text>`).join("");
          const foot = [[85, "Input · 112"], [hx[0], "Hidden · 64"], [hx[1], "Hidden · 64"], [ox, "Output · 3"]]
            .map(([x, t]) => `<text x="${x}" y="338" class="nn-foot">${t}</text>`).join("");
          el.innerHTML = `<div class="nf nn">
              <svg viewBox="0 0 820 350" class="nn-svg" role="img" aria-label="The Q-network: 112 inputs, two hidden layers of 64, 3 outputs">
                ${gapSvg}${inputs}${hidden}${outs}${foot}
              </svg>
              <div class="nf-hint nn-hint"></div>
            </div>`;
          const hint = el.querySelector(".nn-hint"), svg = el.querySelector(".nn-svg");
          const HINT = "Hover the connections between two layers to count their weights.";
          hint.textContent = HINT;
          svg.addEventListener("mouseover", (e) => {
            const g = e.target.closest(".nn-gap");
            svg.querySelectorAll(".nn-gap").forEach((x) => x.classList.toggle("on", x === g));
            svg.classList.toggle("focus", !!g);
            hint.textContent = g ? gaps[+g.dataset.g].text : HINT;
          });
          svg.addEventListener("mouseleave", () => {
            svg.querySelectorAll(".nn-gap").forEach((x) => x.classList.remove("on"));
            svg.classList.remove("focus");
            hint.textContent = HINT;
          });
        }

        function render({ model, el }) {
          ({ layers: renderLayers, inputs: renderInputs, network: renderNetwork })[model.get("kind")](el);
        }
        export default { render };
        """
        _css = r"""
        .nf { font-family: system-ui, sans-serif; display: flex; flex-direction: column; gap: 12px; }
        .nf-row { display: flex; align-items: center; justify-content: center; gap: 14px; flex-wrap: wrap; }
        .nf-card { margin: 0; display: flex; flex-direction: column; gap: 6px; }
        .nf-card figcaption { font-size: 13px; font-weight: 600; display: flex; align-items: center; gap: 6px; }
        .nf-card figcaption i { width: 10px; height: 10px; border-radius: 3px; background: var(--c); }
        .nf-board { width: 150px; height: auto; display: block; }
        .nb-cell { fill: currentColor; fill-opacity: 0.05; stroke: currentColor; stroke-opacity: 0.22; stroke-width: 2; }
        .nb-cell.hl { fill: #f59e0b; fill-opacity: 0.35; stroke: #f59e0b; stroke-opacity: 1; stroke-width: 6; }
        .nf-arrow { font-size: 24px; opacity: 0.5; }
        .nf-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 2px; width: 150px; }
        .nf-grid span { aspect-ratio: 1; display: flex; align-items: center; justify-content: center;
                        font: 12px ui-monospace, monospace; border-radius: 4px; background: #8881; opacity: 0.55; }
        .nf-grid span.on { background: var(--c); color: #fff; font-weight: 700; opacity: 1; }
        .nf-grid span.hl { outline: 2px solid #f59e0b; outline-offset: -1px; opacity: 1; }
        .nf-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
        .nf-hint { font-size: 13px; opacity: 0.75; min-height: 1.3em; }
        .nf button { font: inherit; font-size: 13px; padding: 6px 10px; border-radius: 8px; border: 1px solid #8886;
                     background: transparent; color: inherit; cursor: pointer; white-space: nowrap; }
        .nf button:hover { background: #8882; }
        .nf-pad { display: flex; gap: 6px; flex-wrap: wrap; }

        .nf-heading { display: grid; grid-template-columns: repeat(4, 1fr); gap: 4px; }
        .nf-heading span { display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 6px 8px;
                           border-radius: 6px; background: #8881; font: 14px ui-monospace, monospace; opacity: 0.6; }
        .nf-heading span small { font: 11px system-ui, sans-serif; opacity: 0.8; white-space: nowrap; }
        .nf-heading span.on { background: #f59e0b; color: #fff; font-weight: 700; opacity: 1; }
        .nf-heading span.hl { outline: 2px solid #f59e0b; outline-offset: 1px; opacity: 1; }
        .nf-explain { max-width: 240px; font-size: 13px; line-height: 1.45; }
        .nf-explain p { margin: 0 0 6px; }
        .nf-strip { width: 100%; height: auto; display: block; overflow: visible; }
        .nf-sq { fill: currentColor; fill-opacity: 0.1; }
        .nf-sq.on { fill: var(--c); fill-opacity: 1; }
        .nf-sq.hl { stroke: #f59e0b; stroke-width: 3; fill-opacity: 0.6; }
        .nf-sq.on.hl { fill-opacity: 1; }
        .nf-brace { fill: none; stroke: currentColor; stroke-opacity: 0.35; stroke-width: 1.5; }
        .nf-lbl { font: 600 14px system-ui, sans-serif; text-anchor: middle; }
        .nf-top { font: 600 14px system-ui, sans-serif; text-anchor: middle; fill: currentColor; opacity: 0.7; }
        .nf-funnel { fill: #6b8afd; fill-opacity: 0.06; stroke: #6b8afd; stroke-opacity: 0.35; stroke-dasharray: 4 4; }
        .nf-net { fill: #6b8afd; fill-opacity: 0.15; stroke: #6b8afd; stroke-width: 2; }
        .nf-net-t { font: 700 20px system-ui, sans-serif; text-anchor: middle; fill: currentColor; }
        .nf-wire { fill: none; stroke: #6b8afd; stroke-width: 2; stroke-opacity: 0.6; }
        .nf-out { fill: #8881; stroke: currentColor; stroke-opacity: 0.3; }
        .nf-out-t { font: 15px system-ui, sans-serif; text-anchor: middle; fill: currentColor; }
        .nn-svg { width: 100%; height: auto; display: block; }
        .nn-hit { fill: transparent; }
        .nn-edges path { fill: none; stroke: #6b8afd; stroke-opacity: 0.28; stroke-width: 1; transition: stroke-opacity 0.15s; }
        .nn-svg.focus .nn-edges path { stroke-opacity: 0.08; }
        .nn-svg .nn-gap.on .nn-edges path { stroke-opacity: 0.85; stroke-width: 1.6; }
        .nn-count { font: 700 16px system-ui, sans-serif; text-anchor: middle; fill: currentColor; opacity: 0.6; }
        .nn-gap.on .nn-count { fill: #4a63d8; opacity: 1; }
        .nn-node { fill: #6b8afd; stroke: #4a63d8; stroke-width: 2; }
        .nn-outnode { fill: #30a46c; stroke: #23824f; }
        .nn-dots { font: 22px system-ui, sans-serif; text-anchor: middle; fill: currentColor; opacity: 0.5; }
        .nn-pill { font: 600 14px system-ui, sans-serif; text-anchor: middle; fill: #fff; pointer-events: none; }
        .nn-olbl { font: 15px system-ui, sans-serif; fill: currentColor; }
        .nn-foot { font: 600 14px system-ui, sans-serif; text-anchor: middle; fill: currentColor; opacity: 0.7; }
        .nn-hint { text-align: center; }
        """

    return (StateFigure,)


@app.cell(hide_code=True)
def _(StateFigure, mo):
    mo.ui.anywidget(StateFigure(kind="layers"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    But a still picture does not show which way the snake is moving, so four more numbers say so (one for each direction, with a 1 for the current heading). The network's input is a list of 112 numbers.
    """)
    return


@app.cell(hide_code=True)
def _(StateFigure, mo):
    mo.ui.anywidget(StateFigure(kind="inputs"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## The Q-Network: A Function Instead of a Table

    The Q-network for our Snake game has four layers:

    1. **Input**: the 112 numbers describing the board
    2. **Two hidden layers**: 64 numbers each (this is where the network builds up its own intermediate features)
    3. **Outputs**: 3 numbers, which are Q-values for each action (turn left, go straight, turn right)
    """)
    return


@app.cell(hide_code=True)
def _(StateFigure, mo):
    mo.ui.anywidget(StateFigure(kind="network"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Counting the weights and biases gives:

    - $112\cdot 64 + 64=7{,}232$ weights and biases in the first layer
    - $64\cdot 64 + 64=4{,}160$ weights and biases in the second layer

    How many weights and biases are in the last layer?
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    last_layer_guess = mo.ui.text(placeholder="e.g. 100", label="Weights and biases in the last layer:").form(
        submit_button_label="Check", clear_on_submit=False
    )
    last_layer_guess
    return (last_layer_guess,)


@app.cell(hide_code=True)
def _(last_layer_guess, mo):
    def check_last_layer(raw):
        """Feedback on the reader's count of the last layer's weights and biases."""
        if raw is None:
            return None
        text = raw.strip().replace(",", "").replace(" ", "")
        try:
            guess = float(text)
        except ValueError:
            return mo.callout(mo.md(f"`{raw}` isn't a number. Try something like `100`."), kind="warn")

        solution = mo.md(r"""
        /// details | Show the solution
        Each of the 3 outputs has one weight for each of the 64 numbers in the second hidden layer, plus its own bias:

        $$64\cdot 3 + 3 = 195$$
        ///
        """)
        if guess == 195:
            return mo.callout(mo.md(
                "**Correct: 195.** Each of the 3 outputs gets a weight from each of the 64 hidden "
                "numbers (192 weights), plus one bias each."
            ), kind="success")
        hints = {
            192: "Almost. You counted the weights, but each output also has its own **bias**.",
            67: "That's one weight per hidden number plus one per output. But **every** output "
                "is connected to **every** hidden number.",
            3: "That's only the biases. Each output is also connected to all 64 hidden numbers.",
            64: "That's the number of hidden numbers feeding in. How many outputs does each one connect to?",
            339: "That would be the case if the input were the 112 numbers. The last layer's input "
                 "is the second hidden layer, with 64 numbers.",
            4160: "That's the second layer. The last layer has only 3 outputs.",
        }
        hint = hints.get(guess, "Use the same pattern as above: (numbers in) · (numbers out) + (numbers out).")
        return mo.vstack([
            mo.callout(mo.md(f"**Not quite.** {hint}"), kind="warn"),
            solution,
        ])

    check_last_layer(last_layer_guess.value)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    That's 11,587 adjustable numbers in total. The network's size grows with the number of cells on the board, not with the number of possible boards (recall that a 4x4 board has 84,600 possible boards, so about 250,000 entries in a Q-table).

    /// note
    The weights are shared by every input. Changing them to fit one board also changes the answers for similar boards, which is exactly the generalisation the table lacked (but it's also the source of new problems we'll see later on).
    ///

    ## Learning: The Same Target, Now a Loss

    The Bellman target is unchanged:

    $$
    \text{target}=r+\gamma \max_{a'} Q(s', a')
    $$

    What changes is how the estimate gets corrected. A table cell could be moved directly, by $\alpha$ times the TD error. A network has no cell to edit. Instead, the agent measures how wrong the prediction is with a single number, the **loss**, and adjusts the weights to make it smaller:

    $$
    \text{loss} = \bigl(\text{target} - Q(s,a)\bigr)^2
    $$

    The loss is the squared TD error, so it is 0 when the prediction matches the target and grows as they drift apart. Here is the full process of obtaining the loss for a single step:
    """)
    return


@app.cell(hide_code=True)
def _(LearningStep, mo):
    mo.ui.anywidget(LearningStep())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Based on the loss, we update the network's weights using gradient descent. To learn how gradient descent and backpropagation work, visit <a href="../neural-network-training/" target="_blank" rel="noopener">this notebook</a>.

    In a nutshell, backpropagation works out how the loss changes when each of the 11,587 weights and biases is nudged (the gradient). The gradient points towards a larger loss, so each weight takes a small step in the opposite direction, which is what the minus sign does:

    $$
    w \leftarrow w - \eta \cdot \frac{\partial\,\text{loss}}{\partial w}
    $$

    The step size $\eta$ is the **learning rate**. It does the job $\alpha$ did in the Q-table: small steps learn slowly but steadily, large ones learn fast but can overshoot. In practice the plain rule is usually replaced by an **optimiser** such as Adam, which adapts the step size for each weight (the demo at the end uses Adam).
    """)
    return


@app.cell(hide_code=True)
def _(anywidget, snake6_js):
    class LearningStep(anywidget.AnyWidget):
        """A step-by-step walkthrough of one DQN update on a fixed example:
        state, Q-values, action, reward and next state, target, TD error, loss.
        """

        _esm = snake6_js + r"""
        // One learning step on a fixed example, revealed one quantity at a time.
        const GAMMA = 0.9;
        const S0 = { snake: [[2, 2], [2, 1], [2, 0]], dir: "right", food: [1, 5] };
        const S1 = { snake: [[2, 3], [2, 2], [2, 1]], dir: "right", food: [1, 5] };
        const Q0 = { left: 0.9, straight: 1.4, right: 0.3 };
        const Q1 = { left: 2.1, straight: 3.0, right: 0.4 };
        const ACT = "straight", R = -0.1;
        const MAXQ1 = Math.max(...Object.values(Q1));
        const TARGET = Math.round((R + GAMMA * MAXQ1) * 10) / 10;
        const TD = Math.round((TARGET - Q0[ACT]) * 10) / 10;
        const LOSS = Math.round(TD * TD * 100) / 100;
        const QMAX = 3.5;
        const num = (x) => (x < 0 ? "−" : "") + Math.abs(x);
        const T = {
          qsa: `<span class="w-t w-qsa">Q(s, a)</span>`, r: `<span class="w-t w-r">r</span>`,
          max: `<span class="w-t w-max">max<sub>a′</sub> Q(s′, a′)</span>`,
          target: `<span class="w-t w-target">target</span>`, td: `<span class="w-t w-td">TD error</span>`,
          loss: `<span class="w-t w-loss">loss</span>`,
        };
        const v = (cls, x) => `<span class="w-t w-${cls}">${num(x)}</span>`;
        const STEPS = [
          { name: "State", eq: `s = the board`,
            text: "The agent looks at the board. As we saw above, it reaches the network as 112 numbers." },
          { name: "Predict", eq: `network(s) = Q(s, ·)`,
            text: "One forward pass through the network gives a Q-value for each of the three actions." },
          { name: "Act", eq: `a = ${ACTION_ICON[ACT]} ${ACTION_NAME[ACT]}, &nbsp; ${T.qsa} = ${v("qsa", Q0[ACT])}`,
            text: "ε-greedy: most of the time the agent takes the action with the largest Q-value (with probability ε it would pick a random one). Here that's going straight. Remember its Q-value: it's the prediction we're about to check." },
          { name: "Environment", eq: `${T.r} = ${v("r", R)}, &nbsp; s′ = the new board`,
            text: "The environment moves the snake one cell. It neither ate nor died, so the reward is −0.1, and the board it ends up on is the next state s′." },
          { name: "Look ahead", eq: `${T.max} = ${v("max", MAXQ1)}`,
            text: "The same network now looks at s′. The best it expects from there is 3.0, for going straight again. Nothing is learned from this pass; it only supplies a number for the target." },
          { name: "Target", eq: `${T.target} = ${T.r} + γ · ${T.max} = ${v("r", R)} + ${GAMMA} · ${v("max", MAXQ1)} = ${v("target", TARGET)}`,
            text: `The Bellman target, with γ = ${GAMMA}: the reward we actually got plus the discounted best guess from the next state. It's usually a slightly better estimate than the prediction, because one of its terms is a real reward rather than a guess.` },
          { name: "TD error", eq: `${T.td} = ${T.target} − ${T.qsa} = ${v("target", TARGET)} − ${v("qsa", Q0[ACT])} = ${v("td", TD)}`,
            text: "The prediction for going straight was 1.2 too low. The gap between the bar and the dashed target line is the TD error." },
          { name: "Loss", eq: `${T.loss} = ${T.td}<sup>2</sup> = ${v("td", TD)}<sup>2</sup> = ${v("loss", LOSS)}`,
            text: "Squaring gives the loss. Only the output for going straight is in it: the other two actions weren't taken, so there's no reward and no target for them in this step." },
        ];

        function bars(Q, which, step) {
          return ACTIONS.map((a) => {
            const isAct = which === "s" && a === ACT, isMax = which === "s1" && Q[a] === MAXQ1;
            const pick = (which === "s" && step >= 2 && isAct) || (which === "s1" && step >= 4 && isMax);
            const dim = which === "s" && step >= 7 && !isAct;
            const target = which === "s" && isAct && step >= 5
              ? `<i class="w-target-line" style="left:${(100 * TARGET) / QMAX}%"><b>target ${TARGET}</b></i>` : "";
            const gap = which === "s" && isAct && step >= 6
              ? `<i class="w-gap" style="left:${(100 * Q[a]) / QMAX}%;width:${(100 * (TARGET - Q[a])) / QMAX}%"></i>` : "";
            return `<div class="w-bar ${pick ? "pick" : ""} ${dim ? "dim" : ""} ${which}">
                <span class="w-a">${ACTION_ICON[a]} ${ACTION_NAME[a]}</span>
                <span class="w-track"><i class="w-fill" style="width:${(100 * Q[a]) / QMAX}%"></i>${gap}${target}</span>
                <span class="w-v">${Q[a].toFixed(1)}</span>
              </div>`;
          }).join("");
        }

        function render({ model, el }) {
          const g0 = { ...newGame(), ...S0 }, g1 = { ...newGame(), ...S1 };
          el.innerHTML = `<div class="w" tabindex="0" aria-label="One learning step. Use the left and right arrow keys to move through it.">
              <ol class="w-steps">${STEPS.map((s, k) => `<li><button data-k="${k}"><b>${k + 1}</b> ${s.name}</button></li>`).join("")}</ol>
              <div class="w-stage">
                <div class="w-col" data-from="0">
                  <div class="w-cap">State s</div>${boardSvg(g0, "w-board")}
                  <div class="w-q" data-from="1"><div class="w-cap">Network output for s</div><div class="w-bars w-bars-s"></div></div>
                </div>
                <div class="w-mid" data-from="3"><span>${ACTION_ICON[ACT]} ${ACTION_NAME[ACT]}</span><b>→</b>
                  <span class="w-r">r = ${num(R)}</span></div>
                <div class="w-col" data-from="3">
                  <div class="w-cap">Next state s′</div>${boardSvg(g1, "w-board")}
                  <div class="w-q" data-from="4"><div class="w-cap">Network output for s′</div><div class="w-bars w-bars-s1"></div></div>
                </div>
              </div>
              <div class="w-explain"><div class="w-eq"></div><p class="w-text"></p></div>
              <div class="w-ledger"></div>
              <div class="w-nav"><button class="w-back">← Back</button><span class="w-count"></span><button class="w-next">Next →</button></div>
            </div>`;
          const $ = (s) => el.querySelector(s), root = $(".w");
          let k = 0;
          function show() {
            el.querySelectorAll(".w-steps button").forEach((b, j) => {
              b.classList.toggle("done", j < k); b.classList.toggle("now", j === k);
            });
            el.querySelectorAll("[data-from]").forEach((e) => e.classList.toggle("hidden", k < +e.dataset.from));
            $(".w-bars-s").innerHTML = bars(Q0, "s", k);
            $(".w-bars-s1").innerHTML = bars(Q1, "s1", k);
            $(".w-eq").innerHTML = STEPS[k].eq;
            $(".w-text").textContent = STEPS[k].text;
            const chips = [
              [2, "Q(s, a)", "qsa", Q0[ACT]], [3, "r", "r", R], [4, "max Q(s′, a′)", "max", MAXQ1],
              [5, "target", "target", TARGET], [6, "TD error", "td", TD], [7, "loss", "loss", LOSS],
            ];
            $(".w-ledger").innerHTML = chips.map(([from, label, cls, x]) =>
              `<span class="w-chip w-${cls} ${k < from ? "todo" : ""} ${k === from ? "now" : ""}">
                 <small>${label}</small><b>${k < from ? "?" : num(x)}</b></span>`).join("");
            $(".w-count").textContent = `Step ${k + 1} of ${STEPS.length}`;
            $(".w-back").disabled = k === 0;
            $(".w-next").textContent = k === STEPS.length - 1 ? "↺ Start over" : "Next →";
          }
          const go = (j) => { k = (j + STEPS.length) % STEPS.length; show(); };
          $(".w-next").addEventListener("click", () => go(k === STEPS.length - 1 ? 0 : k + 1));
          $(".w-back").addEventListener("click", () => k > 0 && go(k - 1));
          el.querySelectorAll(".w-steps button").forEach((b) => b.addEventListener("click", () => go(+b.dataset.k)));
          root.addEventListener("keydown", (e) => {
            if (e.key === "ArrowRight" && k < STEPS.length - 1) go(k + 1);
            else if (e.key === "ArrowLeft" && k > 0) go(k - 1);
            else return;
            e.preventDefault();
          });
          show();
        }
        export default { render };
        """
        _css = r"""
        .w { font-family: system-ui, sans-serif; display: flex; flex-direction: column; gap: 14px; outline: none;
             --qsa: #4a63d8; --r: #8a90a0; --max: #8e4ec6; --target: #d97706; --td: #dc2626; --loss: #c2410c; }
        .w-steps { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 4px; }
        .w-steps button { font: inherit; font-size: 12px; padding: 4px 9px; border-radius: 999px; cursor: pointer;
                          border: 1px solid #8885; background: transparent; color: inherit; opacity: 0.6; }
        .w-steps button b { font-weight: 700; margin-right: 2px; }
        .w-steps button.done { opacity: 0.9; background: #6b8afd1f; border-color: #6b8afd66; }
        .w-steps button.now { opacity: 1; background: #6b8afd; border-color: #6b8afd; color: #fff; }
        .w-stage { display: flex; justify-content: center; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
        .w-col { display: flex; flex-direction: column; align-items: center; gap: 8px; width: 260px; }
        .w-board { width: 150px; height: auto; display: block; }
        .nb-cell { fill: currentColor; fill-opacity: 0.05; stroke: currentColor; stroke-opacity: 0.22; stroke-width: 2; }
        .w-cap { font-size: 13px; font-weight: 600; opacity: 0.8; }
        .w-q { width: 100%; display: flex; flex-direction: column; gap: 6px; align-items: center; }
        .w-bars { width: 100%; display: flex; flex-direction: column; gap: 5px; }
        .w-mid { display: flex; flex-direction: column; align-items: center; gap: 2px; margin-top: 70px; font-size: 13px; }
        .w-mid b { font-size: 26px; opacity: 0.5; line-height: 1; }
        .w-r { font-weight: 600; color: var(--r); }
        .hidden { visibility: hidden; }
        .w-col.hidden, .w-mid.hidden { visibility: visible; opacity: 0.12; filter: grayscale(1); }
        .w-col.hidden .w-q, .w-mid.hidden * { visibility: hidden; }
        .w-bar { display: grid; grid-template-columns: 92px 1fr 30px; align-items: center; gap: 6px; font-size: 12px;
                 transition: opacity 0.2s; }
        .w-a { white-space: nowrap; }
        .w-track { position: relative; height: 16px; border-radius: 4px; background: #8881; }
        .w-fill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 4px; background: #6b8afd88; }
        .w-v { font: 12px ui-monospace, monospace; text-align: right; }
        .w-bar.pick .w-fill { background: var(--qsa); }
        .w-bar.s1.pick .w-fill { background: var(--max); }
        .w-bar.pick .w-a, .w-bar.pick .w-v { font-weight: 700; }
        .w-bar.dim { opacity: 0.3; }
        .w-target-line { position: absolute; top: -4px; bottom: -4px; border-left: 2px dashed var(--target); }
        .w-target-line b { position: absolute; top: -15px; left: -24px; font-size: 10px; color: var(--target); white-space: nowrap; }
        .w-gap { position: absolute; top: 3px; bottom: 3px; background: repeating-linear-gradient(45deg, #dc262666 0 3px, transparent 3px 6px);
                 border-top: 1px solid var(--td); border-bottom: 1px solid var(--td); }
        .w-explain { border-radius: 10px; background: #8881; padding: 12px 14px; min-height: 92px; }
        .w-eq { font-size: 17px; font-family: "Iowan Old Style", Georgia, serif; margin-bottom: 6px; }
        .w-text { margin: 0; font-size: 14px; line-height: 1.5; opacity: 0.85; }
        .w-t { font-weight: 600; }
        .w-qsa { color: var(--qsa); } .w-r { color: var(--r); } .w-max { color: var(--max); }
        .w-target { color: var(--target); } .w-td { color: var(--td); } .w-loss { color: var(--loss); }
        .w-ledger { display: flex; gap: 6px; flex-wrap: wrap; justify-content: center; }
        .w-chip { display: flex; flex-direction: column; align-items: center; min-width: 74px; padding: 4px 8px;
                  border-radius: 8px; border: 1px solid currentColor; }
        .w-chip small { font-size: 11px; opacity: 0.85; white-space: nowrap; }
        .w-chip b { font: 700 15px ui-monospace, monospace; }
        .w-chip.todo { color: inherit; opacity: 0.3; border-style: dashed; }
        .w-chip.now { box-shadow: 0 0 0 2px currentColor; }
        .w-nav { display: flex; align-items: center; justify-content: space-between; }
        .w-nav button { font: inherit; font-size: 14px; padding: 6px 14px; border-radius: 8px; border: 1px solid #8886;
                        background: transparent; color: inherit; cursor: pointer; }
        .w-nav button:hover:not(:disabled) { background: #8882; }
        .w-nav button:disabled { opacity: 0.4; cursor: default; }
        .w-next { background: #6b8afd !important; border-color: #6b8afd !important; color: #fff !important; }
        .w-count { font-size: 13px; opacity: 0.7; }
        """

    return (LearningStep,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Problem One: Consecutive Moves Look Alike

    A table cell is independent of every other cell, so learning from a stream of moves in order does no harm. A network shares its weights across all boards, and that makes the order of training data matter.

    If the network learns from each move as it happens, a long stretch along one wall fills its training with that one situation. The weights drift to fit it, and what the network knew about open boards gets overwritten.
    """)
    return


@app.cell(hide_code=True)
def _(anywidget, snake6_js, traitlets):
    class ReplayFigure(anywidget.AnyWidget):
        """Figures for the replay buffer section.
        kind="forget": training on moves in order overwrites what the network knew.
        kind="train": each step adds a record, each training step picks a few at random.
        """

        kind = traitlets.Unicode("forget").tag(sync=True)

        _esm = snake6_js + r"""
        // Helpers shared by the replay-buffer figures.
        const snap = (g) => ({ snake: g.snake.map((p) => [...p]), dir: g.dir, food: g.food && [...g.food] });
        const mini = (s, cls = "rp-mini") => boardSvg({ ...s, over: null }, cls);
        const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));
        const rand = (n) => Math.floor(Math.random() * n);

        // A so-so player: usually heads for the food without dying, sometimes does something random.
        function policy(g, eps = 0.1) {
          if (Math.random() < eps) return ACTIONS[rand(3)];
          const safe = ACTIONS.map((a) => [a, peek(g, a)]).filter(([, p]) => p.event !== "wall" && p.event !== "body");
          if (!safe.length) return ACTIONS[rand(3)];
          const d = ([r, c]) => (g.food ? Math.abs(r - g.food[0]) + Math.abs(c - g.food[1]) : 0) + Math.random() * 0.8;
          return safe.sort((x, y) => d(x[1].next) - d(y[1].next))[0][0];
        }

        // Play one step and return it as a record (s, a, r, s', done). Starts a new game after the last step.
        function playRecord(holder) {
          const g = holder.g, s = snap(g), a = policy(g);
          step(g, a);
          const rec = { s, a, r: g.reward, s1: snap(g), done: !!g.over, id: ++holder.n, used: 0 };
          if (g.over) holder.g = randomGame(3);
          return rec;
        }

        // Run `start` once the element scrolls into view.
        function whenVisible(el, start) {
          if (typeof IntersectionObserver === "undefined") return start();
          const io = new IntersectionObserver((es) => {
            if (es.some((e) => e.isIntersecting)) { io.disconnect(); start(); }
          }, { threshold: 0.4 });
          io.observe(el);
          return () => io.disconnect();
        }

        // ---- 1. Learning from moves in order: one situation crowds out the rest. ----
        function renderForget(el) {
          const P = [];
          for (let c = 0; c < N; c++) P.push([0, c]);
          for (let r = 1; r < N; r++) P.push([r, N - 1]);
          for (let c = N - 2; c >= 0; c--) P.push([N - 1, c]);
          for (let r = N - 2; r >= 1; r--) P.push([r, 0]);
          const frame = (t) => {
            const snake = [3, 2, 1, 0].map((k) => P[(t + k) % P.length]);
            const [h, n] = snake;
            const dir = Object.keys(DIRS).find((d) => same(DIRS[d], [h[0] - n[0], h[1] - n[1]]));
            return { snake, dir, food: [3, 2] };
          };
          const T = 20;
          const probes = [
            { name: "Along a wall", s: frame(1), e0: 0.3, e1: 0.05 },
            { name: "Open board, food ahead", s: { snake: [[3, 2], [3, 1], [3, 0]], dir: "right", food: [3, 5] }, e0: 0.25, e1: 0.95 },
            { name: "Food to the left", s: { snake: [[3, 3], [4, 3], [5, 3]], dir: "up", food: [3, 0] }, e0: 0.35, e1: 1.1 },
            { name: "Own body in the way", s: { snake: [[2, 2], [2, 3], [3, 3], [3, 2], [3, 1]], dir: "left", food: [0, 4] }, e0: 0.3, e1: 0.9 },
          ];
          el.innerHTML = `<div class="rp rp-forget">
              <div class="rp-forget-main">
                <div class="rp-stream-box"><div class="rp-cap">Moves, in the order they happen</div>
                  <div class="rp-stream"><div class="rp-strip"></div></div></div>
                <div class="rp-net">network</div>
                <div class="rp-probes"><div class="rp-cap">How wrong is it on…</div>
                  ${probes.map((p, k) => `<div class="rp-probe">${mini(p.s)}<div><span>${p.name}</span>
                    <span class="rp-err"><i></i></span><b class="rp-err-v"></b></div></div>`).join("")}</div>
              </div>
              <div class="rp-foot"><span class="rp-status"></span><button class="rp-play">▶ Play</button></div>
              <div class="rp-note">An illustration of the pattern, not a recorded training run.</div>
            </div>`;
          const $ = (s) => el.querySelector(s), strip = $(".rp-strip"), net = $(".rp-net");
          const errEls = [...el.querySelectorAll(".rp-probe")];
          let t = 0, run = 0;
          const errAt = (p, t) => p.e0 + (p.e1 - p.e0) * Math.min(1, t / T);
          function paintErrors() {
            probes.forEach((p, k) => {
              const e = errAt(p, t), bar = errEls[k].querySelector(".rp-err i");
              bar.style.width = `${(100 * e) / 1.2}%`;
              bar.style.background = e < 0.4 ? "#30a46c" : e < 0.75 ? "#f59e0b" : "#dc2626";
              errEls[k].querySelector(".rp-err-v").textContent = e.toFixed(2);
            });
            $(".rp-status").textContent = t === 0
              ? "The network starts out decent at everything."
              : t < T ? `Trained on ${t} move${t > 1 ? "s" : ""} in a row, all along a wall.`
              : `After ${T} moves along the wall it's great at walls and has forgotten the rest.`;
          }
          function fill() {
            strip.innerHTML = Array.from({ length: 6 }, (_, k) => `<div class="rp-frame">${mini(frame(t + 1 + k))}</div>`).join("");
          }
          async function play() {
            const me = ++run;
            if (t >= T) t = 0;
            fill(); paintErrors();
            $(".rp-play").textContent = "⏸ Pause";
            while (t < T && me === run) {
              await sleep(350);
              if (me !== run) return;
              const first = strip.firstElementChild, w = first.getBoundingClientRect().width + 6;
              first.animate([{ opacity: 1 }, { opacity: 0, transform: "translateX(-30px) scale(0.6)" }], { duration: 400, fill: "forwards" });
              await strip.animate([{ transform: "none" }, { transform: `translateX(${-w}px)` }],
                                  { duration: 420, easing: "ease-in-out" }).finished;
              if (me !== run) return;
              first.remove();
              t += 1;
              strip.insertAdjacentHTML("beforeend", `<div class="rp-frame">${mini(frame(t + 6))}</div>`);
              net.animate([{ boxShadow: "0 0 0 0 #6b8afd" }, { boxShadow: "0 0 0 10px #6b8afd00" }], { duration: 450 });
              paintErrors();
            }
            if (me === run) { run++; $(".rp-play").textContent = "↺ Replay"; }
          }
          $(".rp-play").addEventListener("click", () => {
            if ($(".rp-play").textContent.includes("Pause")) { run++; $(".rp-play").textContent = "▶ Play"; }
            else play();
          });
          fill(); paintErrors();
          const stop = whenVisible(el, play);
          return () => { run++; stop && stop(); };
        }

        // ---- 2. Each step adds a record; each training step picks a few at random. ----
        function renderTrain(el) {
          const CAP = 12, PICK = 4, holder = { g: randomGame(3), n: 0 };
          let buffer = [], picked = [], newest = null, steps = 0, timer = null;
          for (let i = 0; i < 8; i++) buffer.push(playRecord(holder));
          el.innerHTML = `<div class="rp rp-train">
              <div class="rp-train-main">
                <div class="rp-game"><div class="rp-cap">The agent plays</div><div class="rp-board"></div></div>
                <div class="rp-buf-box">
                  <div class="rp-cap">Replay buffer <span class="rp-fill"></span></div>
                  <div class="rp-slots"></div>
                  <div class="rp-cap rp-pick-cap">Picked for this training step</div>
                  <div class="rp-picked"></div>
                </div>
              </div>
              <div class="rp-foot">
                <span class="rp-status"></span>
                <div class="rp-btns"><button class="rp-auto">▶ Auto</button><button class="rp-next primary">Next step →</button></div>
              </div>
            </div>`;
          const $ = (s) => el.querySelector(s);
          const tile = (r, cls = "") => `<div class="rp-tile ${cls}">${mini(r.s)}
              <span><b>${ACTION_ICON[r.a]}</b> <i class="${r.r > 0 ? "good" : r.r <= -10 ? "bad" : ""}">${fmt(r.r)}</i></span></div>`;
          function draw() {
            const ids = new Set(picked.map((r) => r.id));
            $(".rp-board").innerHTML = boardSvg(holder.g, "rp-big");
            $(".rp-fill").textContent = `${buffer.length}/${CAP} records (a real one keeps ~10,000)`;
            $(".rp-slots").innerHTML = Array.from({ length: CAP }, (_, i) => {
              const r = buffer[i];
              if (!r) return `<div class="rp-tile empty"></div>`;
              return tile(r, `${r === newest ? "new" : ""} ${ids.has(r.id) ? "picked" : ""}`);
            }).join("");
            $(".rp-picked").innerHTML = picked.length ? picked.map((r) => tile(r, "picked")).join("")
              : `<span class="rp-dim">Press Next step.</span>`;
            const newestPicked = newest && ids.has(newest.id);
            $(".rp-status").innerHTML = !steps
              ? "Each step the agent plays goes into the buffer. Then the network trains on a few records picked at random."
              : `Step ${steps}: the new record (<b class="rp-blue">blue</b>) went into the buffer${buffer.length === CAP ? ", the oldest dropped out" : ""}.
                 ${PICK} random records (<b class="rp-orange">orange</b>) were picked for training${newestPicked ? ", and this time the newest is one of them" : ""}.`;
          }
          function next() {
            const rec = playRecord(holder);
            buffer.push(rec);
            if (buffer.length > CAP) buffer.shift();
            newest = rec;
            const pool = [...buffer];
            picked = Array.from({ length: PICK }, () => pool.splice(rand(pool.length), 1)[0]);
            steps++;
            draw();
          }
          $(".rp-next").addEventListener("click", next);
          $(".rp-auto").addEventListener("click", () => {
            if (timer) { clearInterval(timer); timer = null; $(".rp-auto").textContent = "▶ Auto"; }
            else { next(); timer = setInterval(next, 1400); $(".rp-auto").textContent = "⏸ Pause"; }
          });
          draw();
          return () => clearInterval(timer);
        }

        function render({ model, el }) {
          const kind = model.get("kind");
          return ({ forget: renderForget, train: renderTrain })[kind](el);
        }
        export default { render };
        """
        _css = r"""
        .rp { font-family: system-ui, sans-serif; display: flex; flex-direction: column; gap: 12px; }
        .nb-cell { fill: currentColor; fill-opacity: 0.05; stroke: currentColor; stroke-opacity: 0.22; stroke-width: 2; }
        .rp-mini { width: 44px; height: auto; display: block; }
        .rp-cap { font-size: 13px; font-weight: 600; opacity: 0.8; margin-bottom: 6px; }
        .rp-cap span { font-weight: 400; opacity: 0.8; }
        .rp-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
        .rp-status { font-size: 14px; opacity: 0.85; min-height: 1.4em; }
        .rp-note { font-size: 12px; opacity: 0.55; }
        .rp button { font: inherit; font-size: 13px; padding: 6px 12px; border-radius: 8px; border: 1px solid #8886;
                     background: transparent; color: inherit; cursor: pointer; white-space: nowrap; }
        .rp button:hover { background: #8882; }
        .rp button.primary { background: #6b8afd; border-color: #6b8afd; color: #fff; }

        .rp-forget-main { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; justify-content: center; }
        .rp-stream-box { width: 290px; }
        .rp-stream { overflow: hidden; padding: 4px 0; -webkit-mask-image: linear-gradient(90deg, #000 70%, transparent);
                     mask-image: linear-gradient(90deg, #000 70%, transparent); }
        .rp-strip { display: flex; gap: 6px; width: max-content; }
        .rp-frame .rp-mini { width: 56px; }
        .rp-net { padding: 18px 12px; border-radius: 12px; border: 2px solid #6b8afd; background: #6b8afd26;
                  font-weight: 700; font-size: 14px; }
        .rp-net::before { content: "→ "; opacity: 0.5; }
        .rp-net::after { content: " →"; opacity: 0.5; }
        .rp-probes { display: flex; flex-direction: column; gap: 6px; width: 270px; }
        .rp-probe { display: flex; align-items: center; gap: 8px; font-size: 12px; }
        .rp-probe > div { flex: 1; display: grid; grid-template-columns: 1fr 34px; row-gap: 3px; align-items: center; }
        .rp-probe > div > span:first-child { grid-column: 1 / 3; }
        .rp-err { height: 8px; border-radius: 4px; background: #8882; overflow: hidden; }
        .rp-err i { display: block; height: 100%; border-radius: 4px; transition: width 0.4s, background 0.4s; }
        .rp-err-v { font: 12px ui-monospace, monospace; text-align: right; }

        .rp-train-main { display: flex; gap: 18px; align-items: flex-start; flex-wrap: wrap; justify-content: center; }
        .rp-big { width: 170px; height: auto; display: block; }
        .rp-buf-box { flex: 1; min-width: 300px; display: flex; flex-direction: column; }
        .rp-slots { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; margin-bottom: 12px; }
        .rp-picked { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6px; min-height: 76px; }
        .rp-tile { display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 4px; border-radius: 8px;
                   border: 2px solid #8883; background: #8881; transition: border-color 0.2s, background 0.2s; }
        .rp-tile .rp-mini { width: 100%; max-width: 52px; }
        .rp-tile span { font-size: 11px; white-space: nowrap; }
        .rp-tile i { font: normal 11px ui-monospace, monospace; opacity: 0.75; }
        .rp-tile i.good { color: #16a34a; opacity: 1; font-weight: 700; }
        .rp-tile i.bad { color: #dc2626; opacity: 1; font-weight: 700; }
        .rp-tile.empty { border-style: dashed; background: transparent; min-height: 60px; }
        .rp-tile.new { border-color: #4a63d8; background: #4a63d81f; animation: rp-in 0.4s ease-out; }
        .rp-tile.picked { border-color: #f59e0b; background: #f59e0b1f; }
        .rp-tile.new.picked { border-color: #f59e0b; box-shadow: 0 0 0 2px #4a63d8; }
        @keyframes rp-in { from { transform: scale(0.6); opacity: 0; } to { transform: none; opacity: 1; } }
        .rp-pick-cap { color: #d97706; }
        .rp-dim { font-size: 13px; opacity: 0.6; align-self: center; grid-column: 1 / -1; }
        .rp-btns { display: flex; gap: 8px; }
        .rp-blue { color: #4a63d8; } .rp-orange { color: #d97706; }
        .rp-train .rp-status { flex: 1; min-height: 2.8em; }
        @media (max-width: 560px) { .rp-slots, .rp-picked { grid-template-columns: repeat(4, 1fr); } }

        """

    return (ReplayFigure,)


@app.cell(hide_code=True)
def _(ReplayFigure, mo):
    mo.ui.anywidget(ReplayFigure(kind="forget"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This problem becomes even more apparent in real-time games such as the Atari game Breakout, where consecutive frames differ by only a few pixels.

    The fix is a **replay buffer**: a memory that stores each step as a record.

    At every training step the agent draws a small random batch of records (for example 32) from the whole memory. The batch mixes old and new situations, and the loss is averaged over it. These random batches help in several ways:

    - They break up the run of near-identical frames
    - Old experience keeps reminding the network of situations it has not seen recently
    - Each record can be reused many times, so the agent needs to play fewer games

    Learning from old moves is allowed because Q-learning is **off-policy**: the target uses the best Q-value in the next state, not the move the agent actually made next, so a record stays useful even after the agent's behaviour has changed.

    /// note
    The buffer is a fixed size (such as the last 10,000 steps) and old records are dropped as new ones arrive.
    ///
    """)
    return


@app.cell(hide_code=True)
def _(ReplayFigure, mo):
    mo.ui.anywidget(ReplayFigure(kind="train"))
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Problem Two: The Target Keeps Moving

    The target comes from:

    $$
    r+\gamma \cdot \text{the best Q-value in the next state}
    $$

    With a Q-table, that best Q-value is read from a single cell, and updating one cell changes only that cell. Here it comes from the same network that is being trained. Every gradient step changes the weights, which changes the Q-values for the next state, which changes the target the network is being pulled towards. The network is chasing a target that shifts each time it takes a step.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    This feedback loop can make training unstable: an overestimate raises the target, which raises the estimate further, and so on.

    The fix is a second network, the **target network**, used only to compute targets. It starts as a copy of the Q-network, and its weights stay frozen until the next copy. Every so often (for example every 1,000 steps), the Q-network's weights are copied into it.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    # The same training steps without and with a target network. A sketch with
    # made-up numbers, starting from the learning-step example (Q = 1.40, target 2.60).
    BLUE, ORANGE, PURPLE = "#4a63d8", "#d97706", "#8e4ec6"
    rows_moving = [("before training", 1.40, 2.60, None),
                   ("after step 1", 2.00, 3.30, 2.60),
                   ("after step 2", 2.65, 3.54, 3.30),
                   ("after step 4", 3.53, 4.05, 3.54)]
    rows_frozen = [("before training", 1.40, 2.60, None),
                   ("after step 1", 2.00, 2.60, None),
                   ("after step 2", 2.30, 2.60, None),
                   ("after step 4: copy, the target moves once", 2.53, 3.57, 2.60)]

    def panel(x0, title, sub, rows, frozen):
        w, lo, hi, top, dy = 290, 1.0, 4.4, 70, 58
        X = lambda v: x0 + 20 + (w - 40) * (v - lo) / (hi - lo)
        out = [f'<text x="{x0 + w/2}" y="22" class="h">{title}</text>',
               f'<text x="{x0 + w/2}" y="42" class="s">{sub}</text>']
        if frozen:  # a guide showing the target stays put until the copy
            out.append(f'<line x1="{X(2.6)}" x2="{X(2.6)}" y1="{top - 14}" y2="{top + 2*dy + 14}" class="guide"/>')
        for i, (lab, q, T, oldT) in enumerate(rows):
            y = top + i * dy
            copy = frozen and i == 3
            out.append(f'<text x="{x0}" y="{y - 14}" class="lab{" copy" if copy else ""}">{lab}</text>')
            out.append(f'<line x1="{x0 + 10}" x2="{x0 + w - 10}" y1="{y}" y2="{y}" class="axis"/>')
            out.append(f'<line x1="{X(min(q, T))}" x2="{X(max(q, T))}" y1="{y}" y2="{y}" class="gap"/>')
            if oldT is not None:
                out.append(f'<circle cx="{X(oldT)}" cy="{y}" r="7" class="old"/>')
                out.append(f'<path d="M{X(oldT) + 9} {y - 13} L{X(T) - 9} {y - 13}" class="mv" marker-end="url(#tgt-arrow)"/>')
            out.append(f'<circle cx="{X(T)}" cy="{y}" r="8" class="tgt"/>')
            if frozen and not copy:
                out.append(f'<g transform="translate({X(T) - 6} {y - 26})" class="lock"><rect x="0" y="5" width="12" height="9" rx="2"/><path d="M2.5 5V3.5a3.5 3.5 0 0 1 7 0V5" fill="none"/></g>')
            out.append(f'<circle cx="{X(q)}" cy="{y}" r="6" class="est"/>')
        return "\n".join(out)

    def target_picture():
        body = panel(0, "Without a target network", "the target comes from the network being trained", rows_moving, False) + \
               panel(330, "With a target network", "the target comes from a frozen copy", rows_frozen, True)
        return f'''<svg viewBox="-6 0 632 300" class="ti" role="img" aria-label="Three training steps without and with a target network">
      <defs><marker id="tgt-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="{ORANGE}"/></marker></defs>
      <style>
        .ti {{ width: 100%; max-width: 640px; display: block; margin: 0 auto; font-family: system-ui, sans-serif; }}
        .ti .h {{ font-size: 14px; font-weight: 700; text-anchor: middle; fill: currentColor; }}
        .ti .s {{ font-size: 12px; text-anchor: middle; fill: currentColor; opacity: 0.6; }}
        .ti .lab {{ font-size: 11px; fill: currentColor; opacity: 0.6; }}
        .ti .lab.copy {{ fill: {PURPLE}; opacity: 1; font-weight: 600; }}
        .ti .axis {{ stroke: currentColor; stroke-opacity: 0.2; }}
        .ti .gap {{ stroke: {PURPLE}; stroke-opacity: 0.3; stroke-width: 7; stroke-linecap: round; }}
        .ti .gapt {{ font-size: 11px; text-anchor: end; fill: {PURPLE}; }}
        .ti .est {{ fill: {BLUE}; }}
        .ti .tgt {{ fill: none; stroke: {ORANGE}; stroke-width: 3; }}
        .ti .old {{ fill: none; stroke: {ORANGE}; stroke-width: 1.5; stroke-opacity: 0.35; stroke-dasharray: 2 2; }}
        .ti .mv {{ stroke: {ORANGE}; stroke-width: 1.5; fill: none; }}
        .ti .guide {{ stroke: {ORANGE}; stroke-opacity: 0.35; stroke-dasharray: 3 4; }}
        .ti .lock rect {{ fill: {PURPLE}; }} .ti .lock path {{ stroke: {PURPLE}; stroke-width: 1.8; }}
      </style>
      {body}
    </svg>
    <div style="display:flex;gap:18px;justify-content:center;flex-wrap:wrap;font:13px system-ui,sans-serif;margin-top:6px">
      <span><svg width="12" height="12"><circle cx="6" cy="6" r="5" fill="{BLUE}"/></svg> estimate Q(s, a)</span>
      <span><svg width="14" height="14"><circle cx="7" cy="7" r="5.5" fill="none" stroke="{ORANGE}" stroke-width="2.5"/></svg> target</span>
      <span style="color:{PURPLE}">▬ gap between them</span>
    </div>'''

    mo.vstack(
        [
            mo.Html(target_picture()),
            mo.md("<small style='opacity:.6'>A sketch with made-up numbers, not a recorded training run.</small>"),
        ],
        align="center",
    )
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Between copies the target is a fixed number, so the Q-network can settle on it. When the copy happens the target jumps once, and then holds still again.

    To avoid any confusion, "target" on its own still means the number $r+\gamma \cdot \text{max Q}$. The target network is the frozen copy of the network that supplies the Q-values used to build that number.

    /// note | Hard update vs Soft update
    There are two approaches to updating the target network. The approach described above is called **hard updates** (freeze, then copy every $N$ steps). The other approach is called **soft updates**: after every training step, the target network's weights move a small fraction $\tau$ (tau) towards the Q-network's weights. Writing $\theta$ (theta) for the Q-network's weights and $\theta^{-}$ for the target network's weights:

    $$
    \theta^{-} \leftarrow \tau\,\theta + (1 - \tau)\,\theta^{-}
    $$

    Here $\tau$ is small, often around 0.001 to 0.005.
    ///

    ## Exploration

    The network needs exploration for the same reason the Q-table did: a greedy agent can lock onto the first thing that seems to work. DQN uses the same epsilon-greedy rule. Epsilon starts at 1 (fully random) and shrinks on a fixed schedule down to a small floor. In the demo below, $\epsilon$ reaches 0.05 after 10,000 steps by default; you can change that in ⚙ Settings.

    ## Putting It All Together

    Each pass through the loop plays one step of the game and then learns from a random batch of remembered steps.
    """)
    return


@app.cell(hide_code=True)
def _():
    dqn_js = r"""
        // ---- A small DQN in plain JavaScript: 112 → 64 → 64 → 3, ReLU, Adam. ----
        function mulberry32(a) {
          return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
            t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
        }
        const SIZES = [112, 64, 64, 3];

        function makeNet(rng) {
          const L = [];
          for (let l = 0; l < SIZES.length - 1; l++) {
            const nin = SIZES[l], nout = SIZES[l + 1], W = new Float32Array(nin * nout), s = Math.sqrt(2 / nin);
            for (let i = 0; i < W.length; i++) {
              const u = 1 - rng(), v = rng();
              W[i] = s * Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
            }
            L.push({ nin, nout, W, b: new Float32Array(nout) });
          }
          return L;
        }
        const copyNet = (src, dst) => src.forEach((l, i) => { dst[i].W.set(l.W); dst[i].b.set(l.b); });
        const cloneNet = (src) => src.map((l) => ({ ...l, W: l.W.slice(), b: l.b.slice() }));

        // Forward pass; returns the activations of every layer (the last one is the Q-values).
        function forward(net, x) {
          const acts = [x];
          let a = x;
          net.forEach((l, li) => {
            const z = new Float32Array(l.nout);
            for (let o = 0; o < l.nout; o++) {
              let s = l.b[o];
              const row = o * l.nin;
              for (let i = 0; i < l.nin; i++) s += l.W[row + i] * a[i];
              z[o] = li < net.length - 1 && s < 0 ? 0 : s;
            }
            acts.push(z);
            a = z;
          });
          return acts;
        }
        const qValues = (net, x) => forward(net, x)[net.length];

        function makeAdam(net, lr) {
          const z = () => net.map((l) => ({ W: new Float32Array(l.W.length), b: new Float32Array(l.b.length) }));
          return { lr, t: 0, m: z(), v: z(), g: z() };
        }

        // One gradient step on a batch: loss = mean over the batch of (target − Q(s, a))².
        function trainBatch(net, opt, batch) {
          const g = opt.g;
          g.forEach((x) => { x.W.fill(0); x.b.fill(0); });
          let loss = 0;
          for (const { x, a, y } of batch) {
            const acts = forward(net, x);
            const q = acts[net.length];
            const err = q[a] - y;
            loss += err * err;
            let delta = new Float32Array(3);
            delta[a] = (2 * err) / batch.length;
            for (let li = net.length - 1; li >= 0; li--) {
              const l = net[li], ain = acts[li], gl = g[li];
              const dprev = new Float32Array(l.nin);
              for (let o = 0; o < l.nout; o++) {
                const d = delta[o];
                if (d === 0) continue;
                gl.b[o] += d;
                const row = o * l.nin;
                for (let i = 0; i < l.nin; i++) { gl.W[row + i] += d * ain[i]; dprev[i] += d * l.W[row + i]; }
              }
              if (li > 0) for (let i = 0; i < l.nin; i++) if (ain[i] <= 0) dprev[i] = 0;
              delta = dprev;
            }
          }
          // Clip the gradient's overall size, then take an Adam step.
          let norm = 0;
          g.forEach((x) => { for (const v of x.W) norm += v * v; for (const v of x.b) norm += v * v; });
          const scale = Math.min(1, 10 / (Math.sqrt(norm) + 1e-8));
          opt.t += 1;
          const b1 = 0.9, b2 = 0.999, c1 = 1 - b1 ** opt.t, c2 = 1 - b2 ** opt.t;
          net.forEach((l, li) => {
            for (const k of ["W", "b"]) {
              const p = l[k], gr = g[li][k], m = opt.m[li][k], v = opt.v[li][k];
              for (let i = 0; i < p.length; i++) {
                const gi = gr[i] * scale;
                m[i] = b1 * m[i] + (1 - b1) * gi;
                v[i] = b2 * v[i] + (1 - b2) * gi * gi;
                p[i] -= (opt.lr * (m[i] / c1)) / (Math.sqrt(v[i] / c2) + 1e-8);
              }
            }
          });
          return loss / batch.length;
        }

        const encode = (g) => { const L = layers(g); return Float32Array.from([...L.head, ...L.body, ...L.food, ...L.heading]); };
        const argmax = (q) => (q[0] >= q[1] && q[0] >= q[2] ? 0 : q[1] >= q[2] ? 1 : 2);

        // The whole agent: Q-network, target network, replay buffer, ε-greedy.
        function makeAgent(p, seed = 1) {
          const rng = mulberry32(seed);
          const net = makeNet(rng);
          return {
            p, rng, net, target: cloneNet(net), opt: makeAdam(net, p.lr),
            buf: [], bufPos: 0, steps: 0, episodes: 0, copies: 0, g: newGame(), x: null,
            eps: p.eps0, lastLoss: null, apples: [], losses: [], lastQ: null, lastA: null,
          };
        }

        // One pass of the DQN loop. Returns what happened, for drawing.
        function agentStep(A, { learn = true, greedy = false } = {}) {
          const { p } = A;
          if (!A.x) A.x = encode(A.g);
          // 1-2. observe and choose
          const q = qValues(A.net, A.x);
          A.lastQ = q;
          const explore = !greedy && A.rng() < A.eps;
          const a = explore ? Math.floor(A.rng() * 3) : argmax(q);
          A.lastA = a;
          // 3. step
          step(A.g, ACTIONS[a]);
          const r = A.g.reward, done = !!A.g.over, x1 = encode(A.g);
          const ev = { a, r, done, explore, event: A.g.event, over: A.g.over };
          if (!learn) {
            if (done) { A.g = newGame(); A.x = null; } else A.x = x1;
            return ev;
          }
          // 4. remember
          const rec = { x: A.x, a, r, x1, done };
          if (A.buf.length < p.bufferSize) A.buf.push(rec);
          else { A.buf[A.bufPos] = rec; A.bufPos = (A.bufPos + 1) % p.bufferSize; }
          A.steps += 1;
          // 5-7. sample, targets, update
          if (A.buf.length >= Math.max(p.batch, p.warmup)) {
            const batch = [];
            for (let k = 0; k < p.batch; k++) {
              const e = A.buf[Math.floor(A.rng() * A.buf.length)];
              let y = e.r;
              if (!e.done) { const tq = qValues(A.target, e.x1); y += p.gamma * Math.max(tq[0], tq[1], tq[2]); }
              batch.push({ x: e.x, a: e.a, y });
            }
            A.lastLoss = trainBatch(A.net, A.opt, batch);
            A.losses.push(A.lastLoss);
            if (A.losses.length > 5000) A.losses.splice(0, 1000);
          }
          // 8. copy
          if (A.steps % p.targetEvery === 0) { copyNet(A.net, A.target); A.copies += 1; ev.copied = true; }
          A.eps = Math.max(p.epsMin, A.eps * p.epsDecay);
          if (done) {
            A.apples.push(A.g.snake.length - 3);
            A.episodes += 1;
            A.g = newGame(); A.x = null;
          } else A.x = x1;
          return ev;
        }
    """
    return (dqn_js,)


@app.cell(hide_code=True)
def _(anywidget, dqn_js, snake6_js):
    class DQNLoop(anywidget.AnyWidget):
        """The eight stages of the DQN loop as a timeline, one stage per click, on a real (untrained) network."""

        _esm = snake6_js + dqn_js + r"""
        // Shared by the three loop versions: the eight stages on a real (untrained) network.
        // run(k) does the work of stage k and returns { html, summary }.
        const STAGES = [
          { name: "Observe", group: "act" }, { name: "Choose", group: "act" },
          { name: "Step", group: "act" }, { name: "Remember", group: "act" },
          { name: "Sample", group: "learn" }, { name: "Targets", group: "learn" },
          { name: "Update", group: "learn" }, { name: "Copy", group: "learn" },
        ];
        const L_GAMMA = 0.9, L_EPS = 0.3, L_BATCH = 4, L_COPY = 3;
        const shot = (g) => ({ snake: g.snake.map((p) => [...p]), dir: g.dir, food: g.food && [...g.food], over: null });
        const f2 = (x) => (x < 0 ? "−" : "") + Math.abs(x).toFixed(2);

        function makeLoop() {
          const rng = mulberry32(3);
          const A = { net: makeNet(rng), g: newGame(), buf: [], pass: 1, rng };
          A.target = cloneNet(A.net);
          A.opt = makeAdam(A.net, 0.003);
          for (let i = 0; i < 150; i++) {  // some random play, so there is something to sample
            const s = shot(A.g), x = encode(A.g), a = Math.floor(rng() * 3);
            step(A.g, ACTIONS[a]);
            A.buf.push({ s, x, a, r: A.g.reward, s1: shot(A.g), x1: encode(A.g), done: !!A.g.over });
            if (A.g.over) A.g = newGame();
          }
          const cur = {};
          const rec = (e) => `<span class="lp-rec">${boardSvg(e.s, "lp-mini")}<b>${ACTION_ICON[ACTIONS[e.a]]}</b><i>${fmt(e.r)}</i></span>`;
          function run(k) {
            switch (k) {
              case 0: {
                cur.s = shot(A.g); cur.x = encode(A.g);
                return { summary: "the agent looks at the board",
                  html: `<div class="lp-row">${boardSvg(cur.s, "lp-board")}<p>The agent looks at the board: the state <b>s</b>.</p></div>` };
              }
              case 1: {
                const q = qValues(A.net, cur.x), explore = rng() < L_EPS;
                cur.a = explore ? Math.floor(rng() * 3) : argmax(q);
                const name = ACTION_NAME[ACTIONS[cur.a]];
                return { summary: `${explore ? "random move" : "best Q-value"}: ${ACTION_ICON[ACTIONS[cur.a]]} ${name}`,
                  html: `<div class="lp-q">${ACTIONS.map((a, i) => `<span class="${i === cur.a ? "pick" : ""}">${ACTION_ICON[a]} ${f2(q[i])}</span>`).join("")}</div>
                    <p>${explore ? `With probability ε the agent explores: it picks a <b>random</b> move, <b>${name}</b>.`
                                 : `The agent takes the move with the highest Q-value: <b>${name}</b>.`}</p>` };
              }
              case 2: {
                step(A.g, ACTIONS[cur.a]);
                cur.r = A.g.reward; cur.done = !!A.g.over; cur.s1 = shot(A.g); cur.x1 = encode(A.g);
                const what = A.g.over === "wall" ? "hit the wall" : A.g.over === "body" ? "ran into itself"
                  : A.g.over ? "the game ended" : A.g.event === "eat" ? "ate the apple" : "nothing happened";
                return { summary: `${what}, r = ${fmt(cur.r)}`,
                  html: `<div class="lp-row">${boardSvg(cur.s, "lp-board sm")}<span class="lp-arrow">→</span>
                    ${boardSvg({ ...cur.s1, over: A.g.over === "wall" || A.g.over === "body" ? A.g.over : null }, "lp-board sm")}</div>
                    <p>The snake moves and ${what}. Reward <b>r = ${fmt(cur.r)}</b>.</p>` };
              }
              case 3: {
                A.buf.push({ s: cur.s, x: cur.x, a: cur.a, r: cur.r, s1: cur.s1, x1: cur.x1, done: cur.done });
                if (cur.done) A.g = newGame();
                return { summary: `stored, ${A.buf.length} records in memory`,
                  html: `<div class="lp-row">${rec(cur)}</div>
                    <p>The step (s, a, r, s′) goes into the replay buffer, which now holds <b>${A.buf.length}</b> records.</p>` };
              }
              case 4: {
                cur.batchIdx = Array.from({ length: L_BATCH }, () => Math.floor(rng() * A.buf.length));
                cur.batch = cur.batchIdx.map((i) => A.buf[i]);
                return { summary: `${L_BATCH} random records`,
                  html: `<div class="lp-batch">${cur.batch.map(rec).join("")}</div>
                    <p>Pick ${L_BATCH} records at random from the whole buffer (usually 32).</p>` };
              }
              case 5: {
                cur.ys = cur.batch.map((e) => e.done ? e.r : e.r + L_GAMMA * Math.max(...qValues(A.target, e.x1)));
                return { summary: `targets ${cur.ys.map(f2).join(", ")}`,
                  html: `<div class="lp-batch">${cur.batch.map((e, i) => `<span class="lp-tgt">${rec(e)}<b>${f2(cur.ys[i])}</b></span>`).join("")}</div>
                    <p>Each record gets a target, r + γ · max Q(s′), computed by the frozen <b>target network</b>.</p>` };
              }
              case 6: {
                const batch = cur.batch.map((e, i) => ({ x: e.x, a: e.a, y: cur.ys[i] }));
                const lossOf = () => batch.reduce((s, b) => s + (qValues(A.net, b.x)[b.a] - b.y) ** 2, 0) / batch.length;
                const before = lossOf(); trainBatch(A.net, A.opt, batch); const after = lossOf();
                return { summary: `loss ${before.toFixed(2)} → ${after.toFixed(2)}`,
                  html: `<div class="lp-loss">loss <b>${before.toFixed(2)}</b> → <b class="${after < before ? "good" : ""}">${after.toFixed(2)}</b></div>
                    <p>One gradient step nudges the Q-network's weights so its predictions move towards the targets${after < before ? ", and the loss on this batch goes down" : ""}.</p>` };
              }
              case 7: {
                const copy = A.pass % L_COPY === 0, left = L_COPY - (A.pass % L_COPY);
                if (copy) copyNet(A.net, A.target);
                return { summary: copy ? "copied to the target network" : `no copy (next in ${left} pass${left > 1 ? "es" : ""})`, copy,
                  html: copy ? `<p>Every ${L_COPY} passes (here; usually every 1,000 or so steps) the Q-network's weights are <b>copied</b> into the target network.</p>`
                             : `<p>No copy this time: the target network stays frozen. Next copy in <b>${left}</b> pass${left > 1 ? "es" : ""}.</p>` };
              }
            }
          }
          return { A, run, cur };
        }

        // Version 2: a vertical timeline. Finished stages shrink to a one-line summary, the current
        // stage is open, upcoming stages are just names.
        function render({ model, el }) {
          const L = makeLoop(); let stage = 0, outs = [];
          el.innerHTML = `<div class="lp">
              <div class="l2-list"></div>
              <div class="lp-nav"><span class="lp-count"></span><button class="lp-next primary">Next →</button></div>
            </div>`;
          const $ = (s) => el.querySelector(s);
          function draw() {
            $(".l2-list").innerHTML = STAGES.map((st, k) => {
              const head = k === 0 ? `<div class="l2-group act">Act: play one step</div>` : k === 4 ? `<div class="l2-group learn">Learn: from a random batch</div>` : "";
              const state = k < stage ? "done" : k === stage ? "now" : "next";
              const body = k < stage ? `<span class="l2-sum">${outs[k].summary}</span>` : k === stage ? `<div class="l2-body">${outs[k].html}</div>` : "";
              return `${head}<div class="l2-item ${st.group} ${state}"><span class="l2-dot">${k < stage ? "✓" : k + 1}</span>
                <div class="l2-main"><span class="l2-name">${st.name}</span>${body}</div></div>`;
            }).join("");
            $(".lp-count").textContent = `Pass ${L.A.pass}`;
            $(".lp-next").textContent = stage === 7 ? "Next pass →" : "Next →";
          }
          $(".lp-next").addEventListener("click", () => {
            if (stage === 7) { stage = 0; L.A.pass += 1; outs = []; } else stage += 1;
            outs[stage] = L.run(stage); draw();
          });
          outs[0] = L.run(0); draw();
        }
        export default { render };
        """
        _css = r"""
        .lp { font-family: system-ui, sans-serif; display: flex; flex-direction: column; gap: 12px; --act: #4a63d8; --learn: #8e4ec6; max-width: 640px; margin: 0 auto; }
        .nb-cell { fill: currentColor; fill-opacity: 0.05; stroke: currentColor; stroke-opacity: 0.22; stroke-width: 2; }
        .lp p { margin: 8px 0 0; font-size: 14px; line-height: 1.5; }
        .lp-row { display: flex; gap: 12px; align-items: center; }
        .lp-row p { margin: 0; }
        .lp-board { width: 120px; height: auto; flex: none; } .lp-board.sm { width: 100px; }
        .lp-mini { width: 34px; height: auto; display: block; }
        .lp-arrow { font-size: 20px; opacity: 0.6; }
        .lp-rec { display: inline-flex; align-items: center; gap: 4px; padding: 3px 5px; border-radius: 7px; border: 1px solid #8884; background: #8881; }
        .lp-rec b { font-size: 14px; } .lp-rec i { font: normal 11px ui-monospace, monospace; }
        .lp-batch { display: flex; gap: 6px; flex-wrap: wrap; }
        .lp-tgt { display: inline-flex; flex-direction: column; align-items: center; gap: 2px; }
        .lp-tgt > b { font: 700 12px ui-monospace, monospace; color: #d97706; }
        .lp-q { display: flex; gap: 8px; }
        .lp-q span { padding: 4px 10px; border-radius: 7px; border: 1px solid #8884; font: 13px ui-monospace, monospace; }
        .lp-q span.pick { border-color: var(--act); color: #fff; background: var(--act); font-weight: 700; }
        .lp-loss { font-size: 15px; } .lp-loss b { font: 700 18px ui-monospace, monospace; } .lp-loss b.good { color: #16a34a; }
        .lp-nav { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
        .lp-count { font-size: 13px; opacity: 0.65; }
        .lp button { font: inherit; font-size: 13px; padding: 6px 14px; border-radius: 8px; border: 1px solid #8886; background: transparent; color: inherit; cursor: pointer; }
        .lp button:hover { background: #8882; }
        .lp button.primary { background: #6b8afd; border-color: #6b8afd; color: #fff; }

        .l2-list { display: flex; flex-direction: column; }
        .l2-group { font-size: 12px; font-weight: 700; margin: 8px 0 4px; }
        .l2-group.act { color: var(--act); } .l2-group.learn { color: var(--learn); }
        .l2-item { display: grid; grid-template-columns: 26px 1fr; gap: 10px; padding: 4px 0; position: relative; }
        .l2-dot { width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center; font-size: 11px; font-weight: 700;
                  border: 1.5px solid #8886; background: transparent; }
        .l2-item.done .l2-dot { border-color: transparent; color: #fff; }
        .l2-item.act.done .l2-dot { background: #4a63d899; } .l2-item.learn.done .l2-dot { background: #8e4ec699; }
        .l2-item.now .l2-dot { color: #fff; border-color: transparent; }
        .l2-item.act.now .l2-dot { background: var(--act); } .l2-item.learn.now .l2-dot { background: var(--learn); }
        .l2-item.next { opacity: 0.4; }
        .l2-name { font-size: 14px; font-weight: 600; line-height: 22px; }
        .l2-sum { font-size: 13px; opacity: 0.7; margin-left: 8px; }
        .l2-body { border-left: 2px solid #8883; padding: 2px 0 8px 12px; margin-top: 4px; }
        """

    return (DQNLoop,)


@app.cell(hide_code=True)
def _(DQNLoop, mo):
    mo.ui.anywidget(DQNLoop())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Stages 1 to 4 are the same acting loop as in the <a href="../the-table-that-learns/" target="_blank" rel="noopener">Q-table notebook</a>, with a memory added. Stages 5 to 8 replace the single table update: the targets come from the frozen network, the weights of the learning network are adjusted, and every $N$ steps the frozen copy catches up. The loop repeats for many thousands of steps.
    """)
    return


@app.cell(hide_code=True)
def _(anywidget, dqn_js, snake6_js):
    class DQNDemo(anywidget.AnyWidget):
        """Train a DQN (112-64-64-3) on 6x6 Snake in the browser, with adjustable settings."""

        _esm = snake6_js + dqn_js + r"""
        // The full demo: train a DQN on 6x6 Snake in the browser.
        // Each setting is a slider over a list of values.
        const SETTINGS = [
          { k: "gamma", label: "discount γ", values: [0.5, 0.7, 0.8, 0.9, 0.95, 0.99], fmt: (v) => v.toFixed(2) },
          { k: "lr", label: "learning rate", values: [0.0001, 0.0003, 0.001, 0.003, 0.01], fmt: (v) => String(v) },
          { k: "batch", label: "batch size", values: [8, 16, 32, 64], fmt: String },
          { k: "targetEvery", label: "copy to target net every", values: [1, 100, 500, 1000, 5000], fmt: (v) => v.toLocaleString("en-US") },
          { k: "epsSteps", label: "ε reaches 0.05 after", values: [2000, 10000, 30000, 100000], fmt: (v) => `${v / 1000}k` },
        ];
        const DEFAULTS = { lr: 0.001, gamma: 0.9, batch: 32, targetEvery: 500, epsSteps: 10000 };
        const SPEEDS = { watch: { label: "Watch", every: 110 }, fast: { label: "Fast", budget: 12 }, max: { label: "Max", budget: 40 } };
        const nf = (x) => x.toLocaleString("en-US");

        function params(s) {
          return { lr: s.lr, gamma: s.gamma, batch: s.batch, targetEvery: s.targetEvery, bufferSize: 10000, warmup: 500,
                   eps0: 1, epsMin: 0.05, epsDecay: Math.pow(0.05, 1 / s.epsSteps) };
        }

        function lineChart(values, { color, ymin = 0, fmtY = (v) => v.toFixed(1) }) {
          const W = 420, H = 170, ml = 34, mr = 8, mt = 8, mb = 8;
          if (values.length < 2) return `<svg viewBox="0 0 ${W} ${H}" class="dd-chart"><text x="${W / 2}" y="${H / 2}" class="dd-empty">No data yet: press ▶ Train.</text></svg>`;
          const step = Math.max(1, Math.ceil(values.length / 300)), pts = [];
          for (let i = 0; i < values.length; i += step) pts.push([i, values[i]]);
          pts.push([values.length - 1, values[values.length - 1]]);
          const ymax = Math.max(ymin + 1e-6, ...values) * 1.1;
          const X = (i) => ml + ((W - ml - mr) * i) / (values.length - 1), Y = (v) => H - mb - ((H - mt - mb) * (v - ymin)) / (ymax - ymin);
          const ticks = [0, 0.5, 1].map((f) => ymin + f * (ymax - ymin));
          return `<svg viewBox="0 0 ${W} ${H}" class="dd-chart">
              ${ticks.map((v) => `<line x1="${ml}" x2="${W - mr}" y1="${Y(v)}" y2="${Y(v)}" class="dd-grid"/>
                <text x="${ml - 6}" y="${Y(v) + 4}" class="dd-ytick">${fmtY(v)}</text>`).join("")}
              <path d="M${pts.map(([i, v]) => `${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join("L")}" fill="none" stroke="${color}" stroke-width="2"/>
            </svg>`;
        }
        const movingAvg = (xs, w) => { const out = []; let s = 0;
          xs.forEach((x, i) => { s += x; if (i >= w) s -= xs[i - w]; out.push(s / Math.min(i + 1, w)); }); return out; };

        function render({ model, el }) {
          let S = { ...DEFAULTS }, A, seed = 1, running = false, speed = "fast", raf = null, lastWatch = 0;
          let lossHist = [], lossAcc = 0, lossN = 0, tab = "progress", lastChart = 0;
          const reset = () => {
            A = makeAgent(params(S), seed++); lossHist = []; lossAcc = 0; lossN = 0;
          };
          reset();
          el.innerHTML = `<div class="dd">
              <div class="dd-tool">
                <button class="dd-run primary" aria-label="Train or pause">▶</button>
                <div class="dd-seg">${Object.entries(SPEEDS).map(([k, v]) => `<button data-speed="${k}">${v.label}</button>`).join("")}</div>
                <button class="dd-reset" title="Start over with a fresh network" aria-label="Reset">↺</button>
                <span class="dd-info"></span>
                <div class="dd-gearwrap">
                  <button class="dd-gear" aria-expanded="false">⚙ Settings</button>
                  <div class="dd-pop" hidden>
                    ${SETTINGS.map(({ k, label }) => `<label class="dd-slider"><span>${label}</span>
                      <input type="range" data-k="${k}"><output data-o="${k}"></output></label>`).join("")}
                    <p>Changes apply right away, except the ε schedule, which applies after ↺ reset.
                      Copying every step means no target network.</p>
                  </div>
                </div>
              </div>
              <div class="dd-main">
                <div class="dd-game">
                  <div class="dd-board"></div>
                  <div class="dd-q"></div>
                  <div class="dd-status"></div>
                </div>
                <div class="dd-side">
                  <div class="dd-tabs"><button data-tab="progress">Apples per game</button><button data-tab="loss">Loss</button></div>
                  <div class="dd-chart-head"></div><div class="dd-chart-box"></div>
                  <dl class="dd-stats"></dl>
                </div>
              </div>
            </div>`;
          const $ = (s) => el.querySelector(s);

          function drawGame() {
            $(".dd-board").innerHTML = boardSvg(A.g, "dd-svg");
            const q = A.lastQ;
            $(".dd-q").innerHTML = q ? ACTIONS.map((a, k) => `<div class="dd-qrow ${k === A.lastA ? "pick" : ""}">
                <span>${ACTION_ICON[a]} ${ACTION_NAME[a]}</span><b>${q[k].toFixed(2)}</b></div>`).join("") : "";
            const apples = A.g.snake.length - 3;
            $(".dd-status").textContent = running ? `Training… this game: ${apples} apple${apples === 1 ? "" : "s"}.` : "";
          }
          function drawSide() {
            const last = A.apples.slice(-50), avg = last.length ? last.reduce((a, b) => a + b, 0) / last.length : 0;
            $(".dd-info").textContent = `${nf(A.steps)} steps · ${nf(A.episodes)} games · ε ${A.eps.toFixed(2)}`;
            $(".dd-chart-head").textContent = tab === "progress"
              ? "Apples per game, averaged over the last 50 games" : "Loss, averaged over every 100 training steps";
            $(".dd-chart-box").innerHTML = tab === "progress"
              ? lineChart(movingAvg(A.apples, 50), { color: "#30a46c" })
              : lineChart(lossHist, { color: "#c2410c", fmtY: (v) => v.toFixed(2) });
            el.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("on", b.dataset.tab === tab));
            $(".dd-stats").innerHTML = [
              ["Apples per game (last 50)", last.length ? avg.toFixed(1) : "–"],
              ["Best game", A.apples.length ? Math.max(...A.apples) : "–"],
              ["Replay buffer", `${nf(A.buf.length)} / 10,000`],
              ["Copies to target network", nf(A.copies)],
            ].map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
          }
          function trainOne() {
            const before = A.lastLoss, n = A.losses.length;
            agentStep(A);
            if (A.losses.length !== n || A.lastLoss !== before) {
              lossAcc += A.lastLoss; lossN++;
              if (lossN === 100) { lossHist.push(lossAcc / lossN); lossAcc = 0; lossN = 0; }
            }
          }
          function frame(t) {
            raf = requestAnimationFrame(frame);
            if (!running) return;
            if (speed === "watch") {
              if (t - lastWatch < SPEEDS.watch.every) return;
              lastWatch = t;
              trainOne();
            } else {
              const end = performance.now() + SPEEDS[speed].budget;
              while (performance.now() < end) trainOne();
            }
            drawGame();
            if (t - lastChart > 250) { lastChart = t; drawSide(); }
          }
          function setRunning(on) {
            running = on;
            $(".dd-run").textContent = on ? "❚❚" : "▶";
            drawGame(); drawSide();
          }
          $(".dd-run").addEventListener("click", () => setRunning(!running));
          $(".dd-reset").addEventListener("click", () => { reset(); setRunning(false); });
          el.querySelectorAll("[data-speed]").forEach((b) => b.addEventListener("click", () => {
            speed = b.dataset.speed;
            el.querySelectorAll("[data-speed]").forEach((x) => x.classList.toggle("on", x === b));
          }));
          el.querySelector(`[data-speed="${speed}"]`).classList.add("on");
          el.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => { tab = b.dataset.tab; drawSide(); }));
          const gear = $(".dd-gear"), pop = $(".dd-pop");
          const setPop = (open) => { pop.hidden = !open; gear.setAttribute("aria-expanded", open); };
          gear.addEventListener("click", () => setPop(pop.hidden));
          el.addEventListener("click", (e) => { if (!pop.hidden && !$(".dd-gearwrap").contains(e.target)) setPop(false); });
          for (const { k, values, fmt } of SETTINGS) {
            const input = el.querySelector(`[data-k="${k}"]`), out = el.querySelector(`[data-o="${k}"]`);
            input.min = 0; input.max = values.length - 1; input.step = 1;
            input.value = values.indexOf(S[k]);
            out.textContent = fmt(S[k]);
            input.addEventListener("input", () => {
              S[k] = values[+input.value];
              out.textContent = fmt(S[k]);
              const p = params(S);
              for (const key of ["lr", "gamma", "batch", "targetEvery"]) A.p[key] = p[key];
              A.opt.lr = p.lr;
            });
          }
          drawGame(); drawSide();
          raf = requestAnimationFrame(frame);
          return () => cancelAnimationFrame(raf);
        }
        export default { render };
        """
        _css = r"""
        .dd { font-family: system-ui, sans-serif; display: flex; flex-direction: column; gap: 10px; }
        .nb-cell { fill: currentColor; fill-opacity: 0.05; stroke: currentColor; stroke-opacity: 0.22; stroke-width: 2; }
        .dd button, .dd select { font: inherit; font-size: 13px; padding: 6px 10px; border-radius: 8px; border: 1px solid #8886;
                                 background: transparent; color: inherit; cursor: pointer; white-space: nowrap; }
        .dd button:hover { background: #8882; }
        .dd button.primary { background: #6b8afd; border-color: #6b8afd; color: #fff; min-width: 86px; }
        .dd button.on { background: #6b8afd26; border-color: #6b8afd; }
        .dd-seg { display: flex; }
        .dd-seg button { border-radius: 0; margin-left: -1px; }
        .dd-seg button:first-child { border-radius: 8px 0 0 8px; } .dd-seg button:last-child { border-radius: 0 8px 8px 0; }
        .dd-main { display: flex; gap: 28px; align-items: center; justify-content: center; flex-wrap: wrap; }
        .dd-game { width: 230px; display: flex; flex-direction: column; gap: 8px; }
        .dd-svg { width: 100%; height: auto; display: block; }
        .dd-qrow { display: flex; justify-content: space-between; font-size: 13px; padding: 2px 6px; border-radius: 6px; }
        .dd-qrow b { font: 12px ui-monospace, monospace; }
        .dd-qrow.pick { background: #6b8afd22; font-weight: 600; }
        .dd-status { font-size: 13px; opacity: 0.8; min-height: 1.4em; }
        .dd-side { flex: 1 1 280px; min-width: 0; max-width: 440px; display: flex; flex-direction: column; gap: 8px; }
        .dd-tabs { display: flex; gap: 4px; }
        .dd-chart { width: 100%; max-width: 420px; height: auto; display: block; }
        .dd-grid { stroke: currentColor; stroke-opacity: 0.1; }
        .dd-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 14px; margin: 0; }
        .dd-stats dt { font-size: 12px; opacity: 0.65; }
        .dd-stats dd { margin: 0; font: 600 16px system-ui, sans-serif; font-variant-numeric: tabular-nums; }
        .dd-tool { display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
                   padding: 8px 10px; border: 1px solid #8884; border-radius: 12px; }
        .dd-tool .dd-run, .dd-tool .dd-reset { min-width: 38px; }
        .dd-info { flex: 1; font-size: 13px; opacity: 0.8; font-variant-numeric: tabular-nums; white-space: nowrap; }
        .dd-gearwrap { position: relative; }
        .dd-pop { position: absolute; right: 0; top: calc(100% + 8px); z-index: 10; width: 330px;
                  display: flex; flex-direction: column; gap: 8px; padding: 14px;
                  border: 1px solid #8885; border-radius: 12px;
                  background: var(--background, #fff); box-shadow: 0 8px 24px #0003; }
        .dd-pop[hidden] { display: none; }
        .dd-slider { display: grid; grid-template-columns: 11em 1fr 6ch; align-items: center; gap: 10px; font-size: 13px; }
        .dd-slider input { width: 100%; margin: 0; accent-color: #5670d8; }
        .dd-slider output { font-variant-numeric: tabular-nums; font-weight: 600; text-align: right; }
        .dd-pop p { margin: 4px 0 0; font-size: 12px; opacity: 0.65; line-height: 1.4; }
        .dd-chart-head { font-size: 12px; opacity: 0.75; }
        .dd-ytick { font: 10px ui-monospace, monospace; text-anchor: end; fill: currentColor; opacity: 0.55; }
        .dd-empty { font: 12px system-ui, sans-serif; text-anchor: middle; fill: currentColor; opacity: 0.5; }

        """

    return (DQNDemo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Here is the full DQN, training in your browser. Press ▶ to start. **Fast** is selected by default, **Watch** slows it down so you can follow every move, and **Max** trains as quickly as your computer allows.

    Don't expect much at first. For the first 500 steps the agent only fills its memory, and while $\epsilon$ is high almost every move is random. With the default settings, the "Apples per game" chart climbs to about 2 after 10,000 steps and 5–6 after 40,000. Every run is different, so yours may be a little faster or slower.

    Under ⚙ Settings you can change the discount $\gamma$, the learning rate, the batch size, how often the target network is copied, and how quickly $\epsilon$ falls. Most changes apply straight away; a new $\epsilon$ schedule starts with a fresh network after ↺.
    """)
    return


@app.cell(hide_code=True)
def _(DQNDemo, mo):
    mo.ui.anywidget(DQNDemo())
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Conclusion

    A DQN keeps everything from Q-learning (the Bellman target, the TD error and epsilon-greedy exploration) and replaces the table with a neural network that turns 112 numbers into 3 Q-values. Instead of editing a cell, it measures a loss and nudges all 11,587 weights and biases with gradient descent, which lets what it learns on one board carry over to similar boards. Two additions keep that stable: a replay buffer breaks up runs of near-identical moves, and a target network holds the target still between copies.
    """)
    return


if __name__ == "__main__":
    app.run()
