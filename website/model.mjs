export const methods = [
  "native",
  "warnings_only",
  "schema_only",
  "bound_only",
  "features_only",
  "snapshot_only",
  "bound_features",
  "bound_snapshot",
  "features_snapshot",
  "contract",
  "strict_manifest",
];
export const names = {
  native: "Native",
  warnings_only: "Warnings only",
  schema_only: "Schema only",
  bound_only: "Bound only",
  features_only: "Inputs only",
  snapshot_only: "Snapshot only",
  bound_features: "Bound + inputs",
  bound_snapshot: "Bound + snapshot",
  features_snapshot: "Inputs + snapshot",
  contract: "Combined checks",
  strict_manifest: "Strict manifest",
};
export const masks = {
  schema_only: [],
  bound_only: ["bound"],
  features_only: ["features"],
  snapshot_only: ["snapshot"],
  bound_features: ["bound", "features"],
  bound_snapshot: ["bound", "snapshot"],
  features_snapshot: ["features", "snapshot"],
  contract: ["bound", "features", "snapshot"],
  strict_manifest: ["bound", "features", "snapshot"],
};

export function route(tiers, method) {
  if (!methods.includes(method)) throw new Error("Unknown method");
  const passes = (tier) =>
    tier.native &&
    (method === "native" ||
      method === "warnings_only" ||
      (tier.schema && masks[method].every((name) => tier[name])));
  return passes(tiers.cheap)
    ? "cheap"
    : passes(tiers.expensive)
      ? "expensive"
      : "abstain";
}

export function sandbox(values, method = "contract") {
  if (!Number.isFinite(values.bound) || values.bound < 0 || values.bound > 1)
    return { error: "Enter a finite declared bound between 0 and 1" };
  const cheap = {
    native: true,
    schema: true,
    bound: values.bound <= 0.3,
    features:
      (!values.requireSupport || values.supportPresent) &&
      (!values.requireAgreement || values.agreementPresent),
    snapshot: values.snapshotMatches,
  };
  const expensive = {
    native: true,
    schema: true,
    bound: values.expensiveReady,
    features: true,
    snapshot: true,
  };
  return {
    tiers: { cheap, expensive },
    tier: route({ cheap, expensive }, method),
  };
}

export function escape(value) {
  return String(value).replace(
    /[&<>"']/g,
    (character) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        character
      ],
  );
}

export function routeDrawing(
  nativeTier,
  selectedTier,
  { paired = false } = {},
) {
  const active =
    selectedTier === "cheap"
      ? "M24 70H660"
      : "M24 70H392Q416 70 416 94V170Q416 194 440 194H660";
  const native =
    nativeTier === "cheap"
      ? "M24 70H660"
      : "M24 70H392Q416 70 416 94V170Q416 194 440 194H660";
  const stop = selectedTier === "abstain";
  const layer = (path, y, accent, stopped) =>
    `<g transform="translate(0 ${y})"><path d="M24 65H660M24 75H660M392 75V194H660M402 75V184H660" class="rail"/><path d="${path}" class="${accent ? "route-active" : "route-native"}"/><circle cx="24" cy="70" r="9" class="route-node"/><rect x="174" y="50" width="28" height="40" rx="3" class="route-node"/><path d="M330 40v18m0 24v18m18-60v18m0 24v18m18-60v18m0 24v18" class="gate"/><rect x="506" y="174" width="28" height="40" rx="3" class="route-node"/>${stopped ? '<path d="m644 179 30 30m0-30-30 30" class="stop-mark"/>' : `<circle cx="660" cy="${selectedTier === "cheap" && accent ? 70 : !accent && nativeTier === "cheap" ? 70 : 194}" r="14" class="route-outcome"/>`}</g>`;
  return `<svg viewBox="0 0 700 ${paired ? 500 : 230}" class="route-svg" role="img" aria-label="${paired ? `Native: ${escape(nativeTier)}. Selected method: ${escape(selectedTier)}.` : `Selected saved route: ${escape(selectedTier)}.`}">${paired ? layer(native, 0, false, nativeTier === "abstain") : ""}${layer(active, paired ? 265 : 0, true, stop)}<g transform="translate(0 ${paired ? 265 : 0})"><path d="${active}" fill="none" stroke="none" data-motion-path/><circle cx="0" cy="0" r="9" class="route-cursor" data-motion-cursor/></g></svg>`;
}
