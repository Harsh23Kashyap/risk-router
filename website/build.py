"""Publish compact projections of the complete audited bank, never new measurements."""

import html
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
METHODS = [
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
]
NAMES = dict(
    zip(
        METHODS,
        [
            "Native",
            "Warnings only",
            "Schema only",
            "Bound only",
            "Inputs only",
            "Snapshot only",
            "Bound + inputs",
            "Bound + snapshot",
            "Inputs + snapshot",
            "Combined checks",
            "Strict manifest",
        ],
        strict=True,
    )
)


def read(name):
    return json.loads((ROOT / name).read_text())


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def describe(case):
    factors = case["factors"]
    if "schema_mutation" in factors:
        side, mutation = factors["schema_mutation"]
        return side.title() + " · " + mutation.replace("_", " ")
    if "runtime_mutation" in factors:
        side, mutation = factors["runtime_mutation"]
        return side.title() + " · " + mutation.replace("_", " ")
    snapshot = factors["snapshot"]
    suffix = (
        "Matching snapshots"
        if snapshot == "matching"
        else snapshot.replace("_", " ").capitalize() + " differs"
    )
    return suffix + " · " + factors["features"].replace("_", " ")


def projection(case, results, oracle):
    tiers = {}
    for name, tier in case["tiers"].items():
        tiers[name] = {
            **oracle.conditions(tier),
            "native": oracle.native_passes(tier),
            "artifact": tier["artifact"],
            "runtime": tier["runtime"],
            "trusted": tier["trusted"],
        }
    return {
        "id": case["id"],
        "cohort": case["cohort"],
        "description": describe(case),
        "factors": case["factors"],
        "tiers": tiers,
        "results": results,
    }


def case_row(row, selected=False):
    return f'<li><button type="button" data-case="{row["id"]}" aria-pressed="{str(selected).lower()}"><span>{row["id"]}</span><small>{html.escape(row["description"])}</small></button></li>'


def figure(totals, key, title, caption):
    maximum = max(totals[method][key] for method in METHODS) or 1
    bars = []
    for method in METHODS:
        count = totals[method][key]
        bars.append(
            f'<div class="bar-row {"primary-row" if method == "contract" else ""}"><span>{NAMES[method]}</span><div class="bar-track" aria-hidden="true"><span style="--bar:{100 * count / maximum:.6f}%"></span></div><strong>{count:,}</strong></div>'
        )
    return (
        f'<figure><h3>{title}</h3><div class="outcome-bars">'
        + "".join(bars)
        + f"</div><figcaption>{caption}</figcaption></figure>"
    )


def main():
    checker = load_module("delivery_checker", ROOT / "scripts/check_results.py")
    report = read("results/validation.json")
    if checker.inspect_results(ROOT) != report:
        raise ValueError("The complete fresh audit differs from the saved report")
    if report["saved_record_integrity_passed"] is not True:
        raise ValueError("Complete saved-record integrity is required")
    cases = read("inputs/cases.json")
    bank = {}
    with (ROOT / "results/study/routing.jsonl").open() as stream:
        for text in stream:
            row = json.loads(text)
            if row["status"] == "complete":
                bank.setdefault(row["id"], {})[row["method"]] = row["result"]
    if len(bank) != 2636 or any(set(rows) != set(METHODS) for rows in bank.values()):
        raise ValueError("The complete method bank is required")
    projected = [projection(case, bank[case["id"]], checker.oracle) for case in cases]
    opening = next(
        row
        for row in projected
        if row["results"]["native"]["tier"] == "cheap"
        and row["results"]["contract"]["tier"]
        == row["results"]["strict_manifest"]["tier"]
        == "expensive"
    )
    if opening["id"] != "M0001":
        raise ValueError("The disclosed opening-case selection changed")
    index = [
        {
            "id": row["id"],
            "cohort": row["cohort"],
            "description": row["description"],
            "search": (
                row["id"] + " " + json.dumps(row["factors"], sort_keys=True)
            ).replace("_", " "),
            "routes": [row["results"][method]["tier"] for method in METHODS],
            "chunk": number // 64,
        }
        for number, row in enumerate(projected)
    ]
    pairs = []
    with (ROOT / "results/study/calibration.jsonl").open() as stream:
        for text in stream:
            row = json.loads(text)
            if row["status"] == "complete":
                pairs.append(
                    {"kind": row["kind"], "id": row["id"], "result": row["result"]}
                )
    grid_inputs = {row["id"]: row for row in read("inputs/calibration.json")}
    grid = [
        {
            **row["result"],
            "alpha": grid_inputs[row["id"]]["alpha"],
            "examples": len(grid_inputs[row["id"]]["losses"]),
            "columns": len(grid_inputs[row["id"]]["losses"][0]),
        }
        for row in pairs
        if row["kind"] == "grid"
    ]
    policy_rows = "".join(
        f'<tr><th scope="row">{html.escape(row["id"])}</th><td>{len(row["result"]["grid"])}</td><td>{row["result"]["index"]}</td><td>{row["result"]["policy"]["bound"]:.6f}</td><td>{row["result"]["policy"]["se_scale"]:.3f}</td></tr>'
        for row in pairs
        if row["kind"] == "policy"
    )
    counts = report["totals"]
    table = "".join(
        f'<tr><th scope="row">{NAMES[method]}</th><td>{counts[method]["shipments"]:,}</td><td>{counts[method]["forbidden_shipment"]:,}</td><td>{counts[method]["lost_admissible_shipment"]:,}</td><td>{counts[method]["cost"]["expensive_backend_calls"]:,}</td></tr>'
        for method in METHODS
    )
    costs = "".join(
        f'<div class="cost-row"><span>{NAMES[method]}</span><strong>{counts[method]["cost"]["expensive_backend_calls"]:,}</strong><div class="bar-track" aria-hidden="true"><span style="--bar:{100 * counts[method]["cost"]["expensive_backend_calls"] / 2636:.6f}%"></span></div></div>'
        for method in ["native", "contract", "strict_manifest"]
    )
    buttons = "".join(
        f'<button type="button" data-method="{method}" aria-pressed="{str(method == "contract").lower()}">{NAMES[method]}</button>'
        for method in METHODS
    )
    drawing = subprocess.check_output(
        [
            "node",
            "--input-type=module",
            "-e",
            "import {routeDrawing} from './website/model.mjs'; process.stdout.write(routeDrawing('cheap','expensive',{paired:true}));",
        ],
        cwd=ROOT,
        text=True,
    )
    default_drawing = subprocess.check_output(
        [
            "node",
            "--input-type=module",
            "-e",
            "import {routeDrawing} from './website/model.mjs'; process.stdout.write(routeDrawing('cheap','expensive'));",
        ],
        cwd=ROOT,
        text=True,
    )
    values = {
        "STYLES": (WEB / "style.css").read_text(),
        "EDITOR": (WEB / "editor.html").read_text(),
        "HERO_DRAWING": drawing,
        "DEFAULT_DRAWING": default_drawing,
        "METHOD_BUTTONS": buttons,
        "CASE_ROWS": "".join(
            case_row(row, row["id"] == opening["id"]) for row in index[:12]
        ),
        "OUTCOME_FIGURE": figure(
            counts,
            "forbidden_shipment",
            "Shipments outside the declared contract",
            "All 2,636 authored requests per arm. This counts contract conformance, not hallucinations or incorrect answers.",
        ),
        "COST_ROWS": costs,
        "RESULT_TABLE": table,
        "POLICY_TABLE": policy_rows,
        "CAL_OPTIONS": "".join(
            f'<option value="{number}">{html.escape(row["id"].replace("_", " "))}</option>'
            for number, row in enumerate(grid)
        ),
        "INITIAL_DATA": json.dumps(
            {
                "schema": "risk-router/app-v1",
                "opening": opening,
                "calibration": grid,
                "freeze_sha256": report["freeze_sha256"],
            },
            separators=(",", ":"),
            allow_nan=False,
        )
        .replace("<", "\\u003c")
        .replace("&", "\\u0026"),
    }
    page = (WEB / "template.html").read_text()
    for key, value in values.items():
        page = page.replace("@@" + key + "@@", value)
    if "@@" in page:
        raise ValueError("Unresolved application token")
    markup = load_module("delivery_markup", WEB / "check_markup.py")
    markup.check_page(page, (WEB / "app.js").read_text())
    destination = WEB / "dist"
    if destination.exists():
        shutil.rmtree(destination)
    (destination / "data").mkdir(parents=True)
    (destination / "index.html").write_text(page)
    (destination / "data/index.json").write_text(
        json.dumps(
            {"schema": "risk-router/index-v1", "rows": index}, separators=(",", ":")
        )
        + "\n"
    )
    for start in range(0, len(projected), 64):
        (destination / f"data/cases-{start // 64:02d}.json").write_text(
            json.dumps(
                {
                    "schema": "risk-router/cases-v1",
                    "rows": projected[start : start + 64],
                },
                separators=(",", ":"),
                allow_nan=False,
            )
            + "\n"
        )
    for name in ["app.js", "model.mjs", "icon.svg"]:
        shutil.copyfile(WEB / name, destination / name)
    shutil.copytree(WEB / "fonts", destination / "fonts")
    (destination / "summary.json").write_bytes(
        (ROOT / "results/validation.json").read_bytes()
    )
    error = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><base href="/risk-router/"><meta name="robots" content="noindex"><title>Page not found · Risk Router</title><link rel="preload" href="fonts/barlow/barlow-normal-400-latin.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="fonts/barlow-condensed/barlow-condensed-normal-600-latin.woff2" as="font" type="font/woff2" crossorigin><style id="ui-page-styles">'
        + values["STYLES"]
        + '</style></head><body><main id="ui-content" class="wrap error-page"><p class="eyebrow">Risk Router · page not found</p><h1>This route is outside the saved suite</h1><p>The complete authored census and native records are available on the main page.</p><a class="primary" href="/risk-router/">Return to the saved routes</a><button type="button" id="theme-toggle" aria-pressed="false">Dark theme</button></main>'
        + values["EDITOR"]
        + '<script>function syncTheme(){const dark=document.documentElement.dataset.theme==="dark";const button=document.getElementById("theme-toggle");button.textContent=dark?"Light theme":"Dark theme";button.setAttribute("aria-pressed",String(dark));}try{document.documentElement.dataset.theme=localStorage.getItem("risk-router-theme")==="dark"?"dark":"light";}catch{document.documentElement.dataset.theme="light";}syncTheme();document.getElementById("theme-toggle").addEventListener("click",()=>{const theme=document.documentElement.dataset.theme==="dark"?"light":"dark";document.documentElement.dataset.theme=theme;try{localStorage.setItem("risk-router-theme",theme);}catch{}syncTheme();});</script></body></html>'
    )
    markup.check_page(error, "")
    (destination / "404.html").write_text(error)
    print(
        json.dumps(
            {
                "cases": len(projected),
                "methods": 11,
                "opening": opening["id"],
                "chunks": 42,
                "index_bytes": (destination / "data/index.json").stat().st_size,
                "raw_bank_not_served": True,
            }
        )
    )


if __name__ == "__main__":
    main()
