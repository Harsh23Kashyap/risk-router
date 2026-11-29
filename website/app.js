import {
  methods,
  names,
  masks,
  sandbox,
  escape,
  routeDrawing,
} from "./model.mjs";

const get = (id) => document.getElementById(id);
const initial = JSON.parse(get("initial-data").textContent);
const media = matchMedia("(prefers-reduced-motion: reduce)");
const forcedReduction =
  new URLSearchParams(location.search).get("reduce") === "1";
const reduced = () => forcedReduction || media.matches;
const editing = () => get("ui-content").isContentEditable;
const cache = new Map([[initial.opening.id, initial.opening]]);
const chunks = new Map();
let indexPromise;
let rows = [];
let requestVersion = 0;
let motionVersion = 0;
let motion;
let intersection;
let indexFailed = false;
const state = {
  record: initial.opening,
  wanted: initial.opening.id,
  method: "contract",
  tier: "cheap",
  cohort: "all",
  term: "",
  changed: false,
  page: 0,
  stage: 0,
  sandboxMethod: "contract",
};
const pageSize = 12;
const outcome = (tier, hypothetical = false) =>
  tier === "abstain"
    ? hypothetical
      ? "Would abstain"
      : "Abstains"
    : `${tier === "cheap" ? "Cheap" : "Expensive"} ${hypothetical ? "would ship" : "ships"}`;
const numeric = (value, places = 3) =>
  typeof value === "number" && Number.isFinite(value)
    ? value.toFixed(places)
    : "Not supplied";
const human = (value) => String(value).replaceAll("_", " ");
const supplied = (value) =>
  value === undefined
    ? "Absent"
    : value === null
      ? "Not supplied"
      : typeof value === "string"
        ? `"${value}" (string)`
        : typeof value === "boolean"
          ? `${value} (Boolean)`
          : String(value);

function syncTextScale() {
  const scale =
    parseFloat(
      document.documentElement.style.getPropertyValue("--font-scale"),
    ) || 1;
  document.body.dataset.largeType = String(scale >= 1.8);
}
function syncTheme() {
  const dark = document.documentElement.dataset.theme === "dark";
  get("theme-toggle").setAttribute("aria-pressed", String(dark));
  get("theme-toggle").textContent = dark ? "Light theme" : "Dark theme";
}
function stopMotion(message) {
  motionVersion++;
  if (motion) motion.cancel();
  motion = undefined;
  const pause = get("pause-route");
  pause.disabled = true;
  pause.textContent = "Pause";
  if (message) get("motion-status").textContent = message;
}
function pauseMotion() {
  if (motion?.playState !== "running") return;
  motion.pause();
  get("pause-route").textContent = "Resume";
  get("motion-status").textContent =
    "Paused. Resume replays the remaining saved route.";
}
function stages() {
  const chosen = state.record.results[state.method].tier;
  const result = [
    "The authored request enters",
    "The cheap scripted backend returns",
    "The selected checks decide the cheap route",
  ];
  if (chosen !== "cheap") result.push("The expensive scripted backend returns");
  result.push(outcome(chosen));
  return result;
}
function showStep() {
  stopMotion();
  const labels = stages();
  state.stage = (state.stage + 1) % labels.length;
  get("motion-status").textContent =
    `Step ${state.stage + 1} of ${labels.length}: ${labels[state.stage]}`;
}
function playMotion() {
  stopMotion();
  state.stage = 0;
  if (reduced()) return;
  const path = get("route-drawing").querySelector("[data-motion-path]");
  const cursor = get("route-drawing").querySelector("[data-motion-cursor]");
  if (!path || !cursor || typeof cursor.animate !== "function") {
    get("motion-status").textContent =
      "Static route shown. Use Next step for the recorded sequence.";
    return;
  }
  const length = path.getTotalLength();
  const frames = Array.from({ length: 65 }, (_, index) => {
    const point = path.getPointAtLength((length * index) / 64);
    return {
      transform: `translate(${point.x}px, ${point.y}px)`,
      opacity: 1,
      offset: index / 64,
    };
  });
  const version = motionVersion;
  motion = cursor.animate(frames, {
    duration: 2400,
    easing: "linear",
    fill: "forwards",
  });
  get("pause-route").disabled = false;
  get("motion-status").textContent =
    "Replaying the saved route. Travel time is explanatory, not measured latency.";
  motion.onfinish = () => {
    if (version !== motionVersion || editing()) return;
    motion = undefined;
    state.stage = stages().length - 1;
    get("pause-route").disabled = true;
    get("pause-route").textContent = "Pause";
    get("motion-status").textContent =
      "Replay complete. The final saved outcome remains visible.";
  };
}

async function fetchJSON(url, schema) {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Saved data unavailable");
  const value = await response.json();
  if (value.schema !== schema || !Array.isArray(value.rows))
    throw new Error("Saved data shape changed");
  return value.rows;
}
async function loadIndex() {
  if (!indexPromise) {
    indexPromise = fetchJSON("data/index.json", "risk-router/index-v1")
      .then((value) => {
        if (
          value.length !== 2636 ||
          new Set(value.map((row) => row.id)).size !== 2636
        )
          throw new Error("Saved index is incomplete");
        rows = value;
        indexFailed = false;
        return value;
      })
      .catch((error) => {
        indexPromise = undefined;
        indexFailed = true;
        throw error;
      });
  }
  return indexPromise;
}
async function loadCase(identifier) {
  if (cache.has(identifier)) return cache.get(identifier);
  await loadIndex();
  const row = rows.find((item) => item.id === identifier);
  if (!row) throw new Error("The case is absent from the saved index");
  if (!chunks.has(row.chunk)) {
    const key = row.chunk;
    chunks.set(
      key,
      fetchJSON(
        `data/cases-${String(key).padStart(2, "0")}.json`,
        "risk-router/cases-v1",
      )
        .then((values) => {
          for (const value of values) cache.set(value.id, value);
          return values;
        })
        .catch((error) => {
          chunks.delete(key);
          throw error;
        }),
    );
  }
  await chunks.get(row.chunk);
  if (!cache.has(identifier))
    throw new Error("Selected case data is incomplete");
  return cache.get(identifier);
}
async function chooseCase(identifier, focus = false) {
  stopMotion();
  state.wanted = identifier;
  state.tier = "cheap";
  const version = ++requestVersion;
  get("case-view").setAttribute("aria-busy", "true");
  get("case-loading").hidden = false;
  get("case-loading").textContent =
    `Loading ${identifier}. The previous saved record remains visible until it arrives.`;
  get("case-load-error").hidden = true;
  try {
    const value = await loadCase(identifier);
    if (version !== requestVersion) return;
    state.record = value;
    if (editing()) return;
    renderCase();
    if (focus) document.querySelector(`[data-case="${identifier}"]`)?.focus();
  } catch {
    if (version !== requestVersion || editing()) return;
    get("case-view").setAttribute("aria-busy", "false");
    get("case-loading").hidden = true;
    get("case-load-error").hidden = false;
    get("case-load-message").textContent =
      `Could not load ${identifier}. The previous record, ${state.record.id}, remains shown. Retry fetches the selected case again.`;
  }
}
function visibleRows() {
  const term = state.term.trim().toLowerCase();
  const method = methods.indexOf(state.method);
  return rows.filter(
    (row) =>
      (state.cohort === "all" || row.cohort === state.cohort) &&
      (!state.changed || row.routes[method] !== row.routes[0]) &&
      (!term ||
        `${row.search} ${row.description}`.toLowerCase().includes(term)),
  );
}
function renderList(selectVisible = false) {
  if (!rows.length || editing()) return;
  const visible = visibleRows();
  const pages = Math.max(1, Math.ceil(visible.length / pageSize));
  state.page = Math.min(state.page, pages - 1);
  const page = visible.slice(
    state.page * pageSize,
    (state.page + 1) * pageSize,
  );
  if (
    selectVisible &&
    page.length &&
    !page.some((row) => row.id === state.wanted)
  )
    chooseCase(page[0].id);
  get("case-list").innerHTML = page
    .map(
      (row) =>
        `<li><button type="button" data-case="${row.id}" aria-pressed="${row.id === state.wanted}"><span>${row.id}</span><small>${escape(row.description)}</small></button></li>`,
    )
    .join("");
  get("case-count").textContent = visible.length
    ? `Cases ${state.page * pageSize + 1}–${Math.min((state.page + 1) * pageSize, visible.length)} of ${visible.length.toLocaleString("en-US")}`
    : "0 matching saved cases";
  get("page-count").textContent = `Page ${state.page + 1} / ${pages}`;
  get("previous-page").disabled = state.page === 0 || !visible.length;
  get("next-page").disabled = state.page === pages - 1 || !visible.length;
  get("empty-cases").hidden = visible.length !== 0;
  get("case-view").hidden = visible.length === 0;
  get("skip-to-case").hidden = visible.length === 0;
  document
    .querySelectorAll("[data-cohort]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.cohort === state.cohort),
      ),
    );
  get("changed-only").checked = state.changed;
}
function renderTier() {
  const tier = state.record.tiers[state.tier];
  const policy = tier.artifact.policy;
  document
    .querySelectorAll("[data-tier]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.tier === state.tier),
      ),
    );
  const fields = [
    [
      "Schema",
      tier.schema,
      tier.schema
        ? "Required keys and numeric types"
        : "Strict loading contract rejected",
    ],
    [
      "Declared bound",
      tier.bound,
      `${numeric(policy.bound)} / alpha ${numeric(tier.trusted.requested_alpha)}`,
    ],
    [
      "Enabled inputs",
      tier.features,
      policy.w_agree === 0 && policy.w_sup === 0
        ? "Both auxiliary channels disabled"
        : "Agreement/support required when weighted",
    ],
    [
      "Snapshot",
      tier.snapshot,
      tier.snapshot ? "Policy and pipeline match" : "Operator snapshot differs",
    ],
  ];
  get("check-grid").innerHTML = fields
    .map(
      ([label, pass, explanation]) =>
        `<div class="check-item ${pass ? "pass" : "fail"}"><span>${label}</span><strong>${label !== "Schema" && !tier.schema ? "Blocked by schema" : pass ? "Pass" : "Does not pass"}</strong><p>${escape(label === "Declared bound" ? `${supplied(policy.bound)} / alpha ${tier.trusted.requested_alpha}` : explanation)}</p></div>`,
    )
    .join("");
  const called = state.record.results[state.method].events.some(
    (event) => event.event === "backend" && event.tier === state.tier,
  );
  get("audit-note").textContent =
    `Full declared-contract audit of the supplied ${state.tier} inputs. ${called ? "This scripted tier was called in the selected saved arm." : "This tier was not called in the selected saved arm; its authored inputs remain available for inspection."} A selected ablation may enforce only some checks.`;
  get("tier-fields").innerHTML = [
    ["Inspected tier", state.tier],
    ["Raw declared bound", supplied(policy.bound)],
    ["External requested alpha", String(tier.trusted.requested_alpha)],
    ["Native threshold", String(policy.tau_unified)],
    ["Authored retrieval", String(tier.runtime.retrieval)],
    ["Authored entropy", String(tier.runtime.entropy)],
    ["SE validity flag", String(tier.runtime.se_valid)],
    [
      "Agreement value",
      tier.runtime.agreement === null
        ? "Not supplied"
        : String(tier.runtime.agreement),
    ],
    [
      "Support value",
      tier.runtime.support === null
        ? "Not supplied"
        : String(tier.runtime.support),
    ],
    ["Runtime pipeline backend", tier.runtime.pipeline.backend],
    ["Expected pipeline backend", tier.trusted.pipeline.backend],
  ]
    .map(
      ([label, value]) =>
        `<tr><th scope="row">${label}</th><td>${escape(value)}</td></tr>`,
    )
    .join("");
}
function installObserver() {
  intersection?.disconnect();
  intersection = new IntersectionObserver((entries) => {
    if (!entries[0].isIntersecting) pauseMotion();
  });
  intersection.observe(get("record-route"));
}
function renderCase() {
  if (editing()) return;
  stopMotion();
  state.stage = 0;
  const record = state.record;
  const result = record.results[state.method];
  get("case-view").setAttribute("aria-busy", "false");
  get("case-loading").hidden = true;
  get("case-load-error").hidden = true;
  get("case-kind").textContent =
    `Authored ${human(record.cohort)} case · ${names[state.method]}`;
  get("selected-case").textContent = `${record.id} · ${record.description}`;
  get("route-outcome").textContent = outcome(result.tier);
  get("case-description").textContent =
    state.method === "native" || state.method === "warnings_only"
      ? "The unchanged native controller uses its score/SE gate without the added contract veto. Missing-feature warnings already belong to the original implementation."
      : state.method === "strict_manifest"
        ? "Conventional strict-manifest validation uses the same trusted policy, pipeline, declared bound and required inputs as the combined checks."
        : `Shared strict schema, then ${masks[state.method].length ? masks[state.method].map((name) => (name === "features" ? "required inputs" : name)).join(" + ") : "the native score gate"}. The score arithmetic is unchanged.`;
  document
    .querySelectorAll("[data-method]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.method === state.method),
      ),
    );
  document
    .querySelectorAll("[data-case]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.case === state.wanted),
      ),
    );
  get("route-drawing").innerHTML = routeDrawing(
    record.results.native.tier,
    result.tier,
  );
  get("route-text").textContent =
    result.tier === "cheap"
      ? "Request → cheap backend → cheap ships"
      : `Request → cheap backend → expensive backend → ${result.tier === "abstain" ? "abstain" : "expensive ships"}`;
  get("replay-route").disabled = reduced();
  get("motion-status").textContent = reduced()
    ? "Reduced motion: static saved route. Use Next step for the sequence."
    : "A saved route, not a runtime measurement";
  get("native-risk").textContent =
    result.native_scores.unified_risk === null
      ? "Not available"
      : numeric(result.native_scores.unified_risk);
  const finalTier =
    result.tier === "cheap" ? record.tiers.cheap : record.tiers.expensive;
  const finalName = result.tier === "cheap" ? "cheap" : "expensive";
  get("native-risk-label").textContent = `Observed ${finalName}-tier risk`;
  get("native-threshold-label").textContent =
    `Final ${finalName}-tier threshold`;
  get("native-threshold").textContent = numeric(
    finalTier.artifact.policy.tau_unified,
  );
  get("native-calls").textContent =
    `${result.cost.cheap_backend_calls} cheap + ${result.cost.expensive_backend_calls} expensive`;
  get("native-events").innerHTML = result.events
    .map((event) => {
      const text =
        event.event === "controller_started"
          ? "Original controller entered"
          : event.event === "backend"
            ? `${human(event.tier)} scripted backend called`
            : event.event === "support"
              ? `${human(event.tier)} authored support scorer called`
              : `${human(event.tier)} proxy ${event.allowed ? "permits the native score decision" : "vetoes this tier"}${event.reasons.length ? ` · ${event.reasons.map(human).join(", ")}` : ""}${event.parse_error ? ` · native parser: ${event.parse_error.type}` : ""}`;
      return `<li>${escape(text)}</li>`;
    })
    .join("");
  get("case-receipt").textContent = JSON.stringify(
    {
      case_id: record.id,
      method: state.method,
      freeze_sha256: initial.freeze_sha256,
      operator: {
        cheap: record.tiers.cheap.trusted,
        expensive: record.tiers.expensive.trusted,
      },
      native_result: result,
    },
    null,
    2,
  );
  get("selection-status").textContent =
    `${record.id}. ${names[state.method]}. ${outcome(result.tier)}.`;
  renderTier();
  installObserver();
}
function renderCalibration() {
  const row = initial.calibration[Number(get("cal-fixture").value) || 0];
  const upper = Math.max(0, Math.min(1, row.bound));
  const alpha = Math.max(0, Math.min(1, row.alpha));
  get("bound-ruler").innerHTML =
    `<svg viewBox="0 0 700 100" role="img" aria-label="Native upper bound ${row.bound}; requested alpha ${row.alpha}"><path d="M20 65H680" stroke="var(--border)" stroke-width="2"/><path d="M20 57v16m132-16v16m132-16v16m132-16v16m132-16v16m132-16v16" stroke="var(--line)" stroke-width="2"/><path d="M${20 + alpha * 660} 35v46" stroke="var(--ink)" stroke-width="3"/><path d="M${20 + upper * 660} 15v62" stroke="var(--accent)" stroke-width="3"/><path d="m${12 + upper * 660} 15 8-12 8 12" fill="var(--accent)"/></svg>`;
  get("cal-bound").textContent = row.bound.toFixed(6);
  get("cal-alpha").textContent = row.alpha.toFixed(6);
  get("cal-caption").textContent =
    `${row.examples} authored examples, ${row.columns} grid ${row.columns === 1 ? "column" : "columns"}, returned index ${row.index}. ${row.bound <= row.alpha ? "The returned upper bound meets this requested criterion." : "The upper bound exceeds alpha; the returned index is a fallback, not a feasible certificate."}`;
  const hiddenDifference =
    row.bound !== row.alpha && row.bound.toFixed(6) === row.alpha.toFixed(6);
  get("cal-precision").hidden = !hiddenDifference;
  get("cal-precision").textContent =
    `The rounded display hides this boundary difference. Exact upper bound: ${row.bound}; exact alpha: ${row.alpha}. Comparison uses the saved full-precision values.`;
  get("cal-table").innerHTML = initial.calibration
    .map(
      (value) =>
        `<tr><th scope="row">${escape(human(value.id))}</th><td>${value.index}</td><td>${value.bound}</td><td>${value.alpha}</td></tr>`,
    )
    .join("");
}
function sandboxValues() {
  return {
    bound:
      get("sandbox-bound-number").value === ""
        ? NaN
        : Number(get("sandbox-bound-number").value),
    requireSupport: get("require-support").checked,
    supportPresent: get("support-present").checked,
    requireAgreement: get("require-agreement").checked,
    agreementPresent: get("agreement-present").checked,
    snapshotMatches: get("snapshot-matches").checked,
    expensiveReady: get("expensive-ready").checked,
  };
}
function renderSandbox() {
  const result = sandbox(sandboxValues(), state.sandboxMethod);
  const invalid = Boolean(result.error);
  get("sandbox-error").hidden = !invalid;
  get("sandbox-error").textContent = result.error || "";
  get("sandbox-bound-number").setAttribute("aria-invalid", String(invalid));
  if (invalid) {
    get("sandbox-outcome").textContent = "A valid declared bound is required";
    get("sandbox-checks").innerHTML = "";
    get("sandbox-description").textContent =
      "No local route is calculated until the declared bound is valid.";
    get("sandbox-announcement").textContent = "";
    return;
  }
  get("sandbox-outcome").textContent = outcome(result.tier, true);
  get("sandbox-checks").innerHTML = [
    ["Cheap bound", result.tiers.cheap.bound],
    ["Cheap required inputs", result.tiers.cheap.features],
    ["Cheap snapshot", result.tiers.cheap.snapshot],
    ["Expensive bound", result.tiers.expensive.bound],
  ]
    .map(
      ([name, pass]) =>
        `<div class="sandbox-check"><span>${name}</span><strong>${pass ? "Pass" : "Does not pass"}</strong></div>`,
    )
    .join("");
  get("sandbox-description").textContent =
    state.sandboxMethod === "native"
      ? "Native applies the fixed score gate; these additional contract checks do not veto its cheap route."
      : result.tier === "cheap"
        ? "The cheap authored tier meets all three checks."
        : result.tier === "expensive"
          ? "A cheap-tier contract check fails. The eligible expensive tier would be used instead."
          : "The cheap contract does not pass and the expensive bound also exceeds alpha. The local scenario abstains.";
  get("sandbox-announcement").textContent =
    `${names[state.sandboxMethod]}: ${outcome(result.tier, true)}.`;
  document
    .querySelectorAll("[data-sandbox-method]")
    .forEach((button) =>
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.sandboxMethod === state.sandboxMethod),
      ),
    );
}
function resetSandbox() {
  get("sandbox-bound").value = get("sandbox-bound-number").value = "0.4";
  [
    "require-support",
    "support-present",
    "require-agreement",
    "agreement-present",
    "snapshot-matches",
    "expensive-ready",
  ].forEach((id) => {
    get(id).checked = true;
  });
  state.sandboxMethod = "contract";
  renderSandbox();
}
async function readyIndex() {
  try {
    await loadIndex();
    if (editing()) return;
    get("index-error").hidden = true;
    get("cohort-picker").disabled = false;
    get("case-search").disabled = get("changed-only").disabled = false;
    renderList();
  } catch {
    if (editing()) return;
    get("index-error").hidden = false;
    get("cohort-picker").disabled = true;
    get("case-search").disabled = get("changed-only").disabled = true;
  }
}
document.addEventListener(
  "click",
  (event) => {
    if (event.target.closest("#edit-btn"))
      stopMotion("Playback stopped for editing");
  },
  true,
);
document.addEventListener("focusin", (event) => {
  if (event.target.closest("#ui-editor-modal"))
    stopMotion("Playback stopped for source inspection");
});
document.addEventListener("click", (event) => {
  if (editing()) return;
  const button = event.target.closest("button");
  if (!button) return;
  if (button.id === "theme-toggle") {
    const theme =
      document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("risk-router-theme", theme);
    } catch {}
    syncTheme();
  } else if (button.dataset.method) {
    state.method = button.dataset.method;
    state.page = 0;
    renderCase();
    renderList(true);
  } else if (button.dataset.case) {
    chooseCase(button.dataset.case, true);
    document
      .querySelectorAll("[data-case]")
      .forEach((node) =>
        node.setAttribute(
          "aria-pressed",
          String(node.dataset.case === state.wanted),
        ),
      );
  } else if (button.dataset.cohort) {
    state.cohort = button.dataset.cohort;
    state.page = 0;
    stopMotion();
    renderList(true);
  } else if (button.id === "reset-filters") {
    state.cohort = "all";
    state.term = "";
    state.changed = false;
    state.page = 0;
    get("case-search").value = "";
    renderList(true);
    get("case-search").focus();
  } else if (button.id === "previous-page" || button.id === "next-page") {
    state.page += button.id === "next-page" ? 1 : -1;
    renderList(true);
  } else if (button.dataset.tier) {
    state.tier = button.dataset.tier;
    renderTier();
  } else if (button.id === "retry-index") readyIndex();
  else if (button.id === "retry-case") chooseCase(state.wanted);
  else if (button.id === "replay-route") playMotion();
  else if (button.id === "next-step") showStep();
  else if (button.id === "pause-route") {
    if (motion?.playState === "paused") {
      motion.play();
      button.textContent = "Pause";
      get("motion-status").textContent = "Replaying the remaining saved route";
    } else pauseMotion();
  } else if (button.dataset.sandboxMethod) {
    state.sandboxMethod = button.dataset.sandboxMethod;
    renderSandbox();
  } else if (button.id === "reset-sandbox") resetSandbox();
  else if (button.id === "copy-receipt") {
    if (!navigator.clipboard) {
      get("copy-status").textContent =
        "Clipboard unavailable; select the receipt text";
      return;
    }
    navigator.clipboard
      .writeText(get("case-receipt").textContent)
      .then(() => {
        get("copy-status").textContent = "Receipt copied";
      })
      .catch(() => {
        get("copy-status").textContent =
          "Clipboard unavailable; select the receipt text";
      });
  }
});
document.addEventListener("input", (event) => {
  if (editing()) return;
  if (event.target.id === "case-search") {
    state.term = event.target.value;
    state.page = 0;
    stopMotion();
    renderList(true);
  } else if (event.target.id === "sandbox-bound") {
    get("sandbox-bound-number").value = event.target.value;
    renderSandbox();
  } else if (event.target.id === "sandbox-bound-number") {
    if (event.target.value !== "")
      get("sandbox-bound").value = event.target.value;
    renderSandbox();
  }
});
document.addEventListener("change", (event) => {
  if (editing()) return;
  if (event.target.id === "changed-only") {
    state.changed = event.target.checked;
    state.page = 0;
    stopMotion();
    renderList(true);
  } else if (event.target.id === "cal-fixture") renderCalibration();
  else if (event.target.closest(".sandbox-toggles")) renderSandbox();
});
document.addEventListener(
  "keydown",
  (event) => {
    if (
      event.key === "/" &&
      !event.ctrlKey &&
      !event.metaKey &&
      !editing() &&
      !event.target.closest("input,textarea,select,[contenteditable=true]")
    ) {
      event.preventDefault();
      get("case-search").focus();
    }
  },
  true,
);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) pauseMotion();
});
document.addEventListener("ui-font-scale", syncTextScale);
document.addEventListener("ui-content-restored", () => {
  syncTextScale();
  syncTheme();
  renderCase();
  renderList();
  renderCalibration();
  renderSandbox();
  get("case-search").value = state.term;
  get("index-error").hidden = !indexFailed;
  get("case-search").disabled = get("changed-only").disabled = !rows.length;
  get("cohort-picker").disabled = !rows.length;
});
media.addEventListener("change", () => {
  document.documentElement.dataset.reducedMotion = String(reduced());
  stopMotion();
  if (!editing()) renderCase();
});
try {
  document.documentElement.dataset.theme =
    localStorage.getItem("risk-router-theme") === "dark" ? "dark" : "light";
} catch {
  document.documentElement.dataset.theme = "light";
}
document.documentElement.dataset.reducedMotion = String(reduced());
syncTextScale();
syncTheme();
renderCase();
renderCalibration();
renderSandbox();
readyIndex();
