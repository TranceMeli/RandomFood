#!/usr/bin/env python3
"""Führt alle Tests aus und baut daraus ein Dashboard: test-report/index.html.

    python scripts/test_dashboard.py                 # alles ausführen (Backend, Frontend, Prüfungen, E2E)
    python scripts/test_dashboard.py --skip e2e      # ohne die langsamen Browser-Tests
    python scripts/test_dashboard.py --only backend  # nur eine Gruppe
    python scripts/test_dashboard.py --render-only   # Dashboard aus den letzten Ergebnissen neu bauen
    python scripts/test_dashboard.py --open          # danach im Browser öffnen

Nur die Standardbibliothek; die Testwerkzeuge liefern ihre Ergebnisse als JUnit-XML bzw. JSON.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import webbrowser
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
OUT = ROOT / "test-report"
HISTORY_LIMIT = 40
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

GROUPS = ["checks", "backend", "frontend", "e2e"]


# --- Ausführen ---------------------------------------------------------------------------------


def backend_python() -> str:
    venv = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return str(venv) if venv.exists() else sys.executable


def tool(name: str) -> str:
    return shutil.which(name) or name


def run(cmd: list[str], cwd: Path, env: dict | None = None) -> tuple[int, float, str]:
    """Führt einen Befehl aus und gibt Rückgabewert, Dauer in Sekunden und das Ende der Ausgabe zurück."""
    started = time.monotonic()
    process = subprocess.run(cmd, cwd=cwd, env={**os.environ, **(env or {})}, capture_output=True, text=True, encoding="utf-8", errors="replace")
    seconds = time.monotonic() - started
    output = ANSI.sub("", (process.stdout or "") + (process.stderr or ""))
    return process.returncode, seconds, "\n".join(output.strip().splitlines()[-25:])


def log(message: str) -> None:
    print(f"[dashboard] {message}", flush=True)


def clean(text: str | None, limit: int = 1800) -> str:
    text = ANSI.sub("", text or "").strip()
    return text if len(text) <= limit else text[:limit] + " …"


# --- Ergebnisse einlesen ----------------------------------------------------------------------


def test(suite: str, category: str, group: str, name: str, status: str, duration_ms: float, file: str = "", message: str = "", project: str = "") -> dict:
    return {
        "suite": suite,
        "category": category,
        "group": group,
        "name": name,
        "status": status,
        "duration": round(duration_ms, 1),
        "file": file,
        "message": clean(message),
        "project": project,
    }


def pytest_category(file: str) -> str:
    name = Path(file).stem
    if name in {"test_security", "test_input_validation", "test_cookie_auth"}:
        return "Security"
    if name == "test_api_contract":
        return "API contract"
    if name == "test_query_counts":
        return "Performance"
    return "Backend unit and integration"


def read_pytest(path: Path) -> list[dict]:
    if not path.exists():
        return []
    tests = []
    for case in ET.parse(path).getroot().iter("testcase"):
        classname = case.get("classname", "")
        file = classname.replace(".", "/") + ".py"
        failure = case.find("failure") if case.find("failure") is not None else case.find("error")
        status = "failed" if failure is not None else "skipped" if case.find("skipped") is not None else "passed"
        message = ""
        if failure is not None:
            message = (failure.get("message") or "") + "\n" + (failure.text or "")
        tests.append(
            test("pytest", pytest_category(file), classname.split(".")[0], case.get("name", ""), status, float(case.get("time", 0)) * 1000, file, message)
        )
    return tests


def read_vitest(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    tests = []
    for file_result in data.get("testResults", []):
        file = file_result["name"].replace("\\", "/")
        relative = file.split("/src/", 1)[-1]
        group = relative.split("/")[0] if "/" in relative else "src"
        for item in file_result.get("assertionResults", []):
            status = {"passed": "passed", "failed": "failed"}.get(item["status"], "skipped")
            title = " › ".join([*item.get("ancestorTitles", []), item["title"]])
            tests.append(test("vitest", "Frontend unit", group, title, status, item.get("duration") or 0, relative, "\n".join(item.get("failureMessages", []))))
    return tests


def read_playwright(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    tests: list[dict] = []

    def walk(suite: dict, titles: list[str], file: str) -> None:
        file = suite.get("file") or file
        own = [suite["title"]] if suite.get("title") and suite["title"] != file else []
        for spec in suite.get("specs", []):
            for item in spec.get("tests", []):
                results = item.get("results", [])
                status = {"expected": "passed", "unexpected": "failed", "flaky": "flaky", "skipped": "skipped"}.get(item.get("status"), "skipped")
                error = ""
                for result in reversed(results):
                    if result.get("error"):
                        error = result["error"].get("message", "")
                        break
                category = "Accessibility" if "accessibility" in file else "End-to-end"
                title = " › ".join([*titles, *own, spec["title"]])
                tests.append(test("playwright", category, Path(file).name, title, status, sum(r.get("duration", 0) for r in results), file, error, item.get("projectName", "")))
        for child in suite.get("suites", []):
            walk(child, [*titles, *own], file)

    for top in data.get("suites", []):
        walk(top, [], top.get("file") or top.get("title", ""))
    return tests


# --- Gruppen -----------------------------------------------------------------------------------


def run_checks() -> list[dict]:
    py = backend_python()
    npx, npm = tool("npx"), tool("npm")
    checks = [
        ("Lint (ESLint)", [npx, "eslint", "."], FRONTEND),
        ("Type check (vue-tsc)", [npx, "vue-tsc", "-b"], FRONTEND),
        ("Production build (Vite)", [npm, "run", "build"], FRONTEND),
        ("Django system check", [py, "manage.py", "check"], BACKEND),
        ("Migrations up to date", [py, "manage.py", "makemigrations", "--check", "--dry-run"], BACKEND),
        ("Dependency audit (npm, runtime)", [npm, "audit", "--omit=dev", "--audit-level=moderate"], FRONTEND),
    ]
    results = []
    for name, cmd, cwd in checks:
        log(f"Prüfung: {name}")
        code, seconds, output = run(cmd, cwd)
        results.append(test("checks", "Quality gates", "checks", name, "passed" if code == 0 else "failed", seconds * 1000, message=output if code else ""))
    return results


def run_backend() -> list[dict]:
    log("Backend (pytest)")
    OUT.mkdir(exist_ok=True)
    path = OUT / "pytest.xml"
    path.unlink(missing_ok=True)
    code, _, output = run([backend_python(), "-m", "pytest", "-q", f"--junitxml={path}"], BACKEND)
    tests = read_pytest(path)
    if not tests:
        tests = [test("pytest", "Backend unit and integration", "pytest", "pytest ist nicht gelaufen", "failed", 0, message=output)]
    return tests


def run_frontend() -> list[dict]:
    log("Frontend (Vitest)")
    path = OUT / "vitest.json"
    path.unlink(missing_ok=True)
    code, _, output = run([tool("npx"), "vitest", "run", "--reporter=json", f"--outputFile={path}"], FRONTEND)
    tests = read_vitest(path)
    if not tests:
        tests = [test("vitest", "Frontend unit", "vitest", "Vitest ist nicht gelaufen", "failed", 0, message=output)]
    return tests


def run_e2e(projects: list[str]) -> list[dict]:
    log("End-to-End (Playwright) – das dauert einige Minuten")
    path = OUT / "playwright.json"
    path.unlink(missing_ok=True)
    cmd = [tool("npx"), "playwright", "test", "--reporter=json"]
    for project in projects:
        cmd += [f"--project={project}"]
    code, _, output = run(cmd, FRONTEND, {"PLAYWRIGHT_JSON_OUTPUT_NAME": str(path)})
    tests = read_playwright(path)
    if not tests:
        tests = [test("playwright", "End-to-end", "playwright", "Playwright ist nicht gelaufen", "failed", 0, message=output)]
    return tests


# --- Zusammenfassen -----------------------------------------------------------------------------


def count(tests: list[dict]) -> dict:
    total = len(tests)
    by = {s: sum(1 for t in tests if t["status"] == s) for s in ("passed", "failed", "flaky", "skipped")}
    return {"total": total, **by, "duration": round(sum(t["duration"] for t in tests) / 1000, 1)}


def git_info() -> dict:
    def git(*args: str) -> str:
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    return {"commit": git("rev-parse", "--short", "HEAD"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def summarize(tests: list[dict], started: dt.datetime, seconds: float) -> dict:
    categories: dict[str, dict] = {}
    for name in dict.fromkeys(t["category"] for t in tests):
        categories[name] = count([t for t in tests if t["category"] == name])
    return {
        "time": started.isoformat(timespec="seconds"),
        "seconds": round(seconds, 1),
        **git_info(),
        **count(tests),
        "categories": categories,
    }


def update_history(summary: dict, keep: bool) -> list[dict]:
    path = OUT / "history.json"
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    if keep and not any(h["time"] == summary["time"] for h in history):
        history.append({k: summary[k] for k in ("time", "seconds", "commit", "dirty", "total", "passed", "failed", "flaky", "skipped", "categories")})
    history = history[-HISTORY_LIMIT:]
    path.write_text(json.dumps(history, indent=1), encoding="utf-8")
    return history


# --- HTML --------------------------------------------------------------------------------------

STATUS_LABEL = {"passed": "Passed", "failed": "Failed", "flaky": "Flaky", "skipped": "Skipped"}
STATUS_ICON = {"passed": "✓", "failed": "✗", "flaky": "⚠", "skipped": "–"}


def esc(value: object) -> str:
    return html.escape(str(value))


def badge(status: str) -> str:
    return f'<span class="badge {status}"><span aria-hidden="true">{STATUS_ICON[status]}</span> {STATUS_LABEL[status]}</span>'


def seconds_text(seconds: float) -> str:
    if seconds >= 120:
        return f"{int(seconds // 60)} min {int(seconds % 60)} s"
    return f"{seconds:.1f} s"


def bar(counts: dict) -> str:
    total = max(counts["total"], 1)
    parts = "".join(
        f'<span class="seg {status}" style="width:{counts[status] / total * 100:.2f}%"></span>' for status in ("passed", "flaky", "failed", "skipped") if counts[status]
    )
    return f'<div class="bar" role="img" aria-label="{counts["passed"]} passed, {counts["failed"]} failed, {counts["flaky"]} flaky, {counts["skipped"]} skipped">{parts}</div>'


def kpi(label: str, value: str, tone: str = "") -> str:
    return f'<div class="kpi {tone}"><dt>{esc(label)}</dt><dd>{value}</dd></div>'


def trend_svg(history: list[dict]) -> str:
    if len(history) < 2:
        return '<p class="muted">The trend appears after at least two runs. Each run of this script is stored in <code>test-report/history.json</code>.</p>'
    width, height, pad = 640, 190, 28
    n = len(history)
    xs = [pad + i * (width - 2 * pad) / (n - 1) for i in range(n)]
    rates = [100 * h["passed"] / h["total"] if h["total"] else 0 for h in history]
    low = min(min(rates), 95)
    ys = [pad + (100 - r) / (100 - low) * (height - 2 * pad) for r in rates]
    durations = [h["seconds"] for h in history]
    top = max(max(durations), 1)
    dy = [height - pad - d / top * (height - 2 * pad) for d in durations]
    line = lambda pts: " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)  # noqa: E731
    dots = "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="dot {"ok" if h["failed"] == 0 else "bad"}"><title>{esc(h["time"][:16].replace("T", " "))} · {h["passed"]}/{h["total"]} passed · {h["seconds"]:.0f} s · {esc(h["commit"])}</title></circle>'
        for (x, y), h in zip(zip(xs, ys), history)
    )
    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="Pass rate and duration of the last {n} runs" class="trend">'
        f'<text x="{pad}" y="14" class="axis">Pass rate (%, {low:.0f}–100)</text>'
        f'<polyline points="{line(zip(xs, ys))}" class="l-rate"/>{dots}'
        f'<text x="{width - pad}" y="14" class="axis" text-anchor="end">Duration (up to {top:.0f} s)</text>'
        f'<polyline points="{line(zip(xs, dy))}" class="l-time"/></svg>'
    )


def render(tests: list[dict], summary: dict, history: list[dict], ran: list[str]) -> str:
    overall = "failed" if summary["failed"] else "flaky" if summary["flaky"] else "passed"
    headline = {"passed": "All tests passed", "flaky": "Passed, but with flaky tests", "failed": f"{summary['failed']} test(s) failed"}[overall]
    rate = 100 * summary["passed"] / summary["total"] if summary["total"] else 0

    pyramid_order = ["Frontend unit", "Backend unit and integration", "Security", "API contract", "Performance", "End-to-end", "Accessibility", "Quality gates"]
    cats = summary["categories"]
    pyramid = "".join(
        f'<tr><th scope="row">{esc(name)}</th><td class="num">{cats[name]["total"]}</td><td class="barcell">{bar(cats[name])}</td>'
        f'<td class="num">{cats[name]["failed"]}</td><td class="num">{seconds_text(cats[name]["duration"])}</td></tr>'
        for name in [*pyramid_order, *[c for c in cats if c not in pyramid_order]]
        if name in cats
    )

    e2e = [t for t in tests if t["suite"] == "playwright"]
    projects = list(dict.fromkeys(t["project"] for t in e2e))
    browsers = (
        "".join(
            f'<tr><th scope="row">{esc(p)}</th><td class="num">{c["total"]}</td><td class="barcell">{bar(c)}</td><td class="num">{c["failed"] + c["flaky"]}</td><td class="num">{seconds_text(c["duration"])}</td></tr>'
            for p in projects
            for c in [count([t for t in e2e if t["project"] == p])]
        )
        or '<tr><td colspan="5" class="muted">No end-to-end tests in this run.</td></tr>'
    )

    pytest_tests = [t for t in tests if t["suite"] == "pytest"]
    apps = list(dict.fromkeys(t["group"] for t in pytest_tests))
    backend_apps = (
        "".join(
            f'<tr><th scope="row">{esc(a)}</th><td class="num">{c["total"]}</td><td class="barcell">{bar(c)}</td><td class="num">{c["failed"]}</td><td class="num">{seconds_text(c["duration"])}</td></tr>'
            for a in sorted(apps, key=lambda a: -len([t for t in pytest_tests if t["group"] == a]))
            for c in [count([t for t in pytest_tests if t["group"] == a])]
        )
        or '<tr><td colspan="5" class="muted">Backend tests were not part of this run.</td></tr>'
    )

    gates = "".join(
        f'<tr><th scope="row">{esc(t["name"])}</th><td>{badge(t["status"])}</td><td class="num">{seconds_text(t["duration"] / 1000)}</td></tr>' for t in tests if t["suite"] == "checks"
    ) or '<tr><td colspan="3" class="muted">Quality gates were not part of this run.</td></tr>'

    failing = [t for t in tests if t["status"] in ("failed", "flaky")]
    if failing:
        problems = "".join(
            f'<details class="problem" open><summary>{badge(t["status"])} <strong>{esc(t["name"])}</strong> <span class="muted">{esc(t["suite"])}{" · " + esc(t["project"]) if t["project"] else ""} · {esc(t["file"])}</span></summary><pre>{esc(t["message"] or "No message recorded.")}</pre></details>'
            for t in failing
        )
    else:
        problems = '<p class="ok-note"><span aria-hidden="true">✓</span> No failed or flaky tests in this run.</p>'

    slowest = "".join(
        f'<tr><th scope="row">{esc(t["name"])}</th><td>{esc(t["suite"])}{" · " + esc(t["project"]) if t["project"] else ""}</td><td class="num">{seconds_text(t["duration"] / 1000)}</td></tr>'
        for t in sorted((t for t in tests if t["suite"] != "checks"), key=lambda t: -t["duration"])[:10]
    )

    runs = "".join(
        f'<tr><td>{esc(h["time"][:16].replace("T", " "))}</td><td><code>{esc(h["commit"] or "–")}{"*" if h["dirty"] else ""}</code></td><td class="num">{h["passed"]}/{h["total"]}</td>'
        f'<td class="num">{h["failed"]}</td><td class="num">{h["flaky"]}</td><td class="num">{seconds_text(h["seconds"])}</td></tr>'
        for h in reversed(history[-8:])
    )

    category_options = "".join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in dict.fromkeys(t["category"] for t in tests))
    data = json.dumps(tests, ensure_ascii=False).replace("</", "<\\/")
    when = dt.datetime.fromisoformat(summary["time"]).strftime("%d %b %Y, %H:%M")
    commit = f'{esc(summary["commit"])}{" (uncommitted changes)" if summary["dirty"] else ""}' if summary["commit"] else "no git info"
    parts = ", ".join(ran) or "nothing"

    return TEMPLATE.replace("__OVERALL__", overall).replace("__HEADLINE__", esc(headline)).replace("__BADGE__", badge(overall)).replace(
        "__META__", f"{when} · {commit} · branch {esc(summary['branch'] or '–')} · ran: {esc(parts)}"
    ).replace(
        "__KPIS__",
        kpi("Tests", str(summary["total"]))
        + kpi("Passed", str(summary["passed"]), "passed")
        + kpi("Failed", str(summary["failed"]), "failed" if summary["failed"] else "")
        + kpi("Flaky", str(summary["flaky"]), "flaky" if summary["flaky"] else "")
        + kpi("Skipped", str(summary["skipped"]))
        + kpi("Pass rate", f"{rate:.1f} %")
        + kpi("Duration", seconds_text(summary["seconds"])),
    ).replace("__PYRAMID__", pyramid).replace("__GATES__", gates).replace("__BROWSERS__", browsers).replace("__APPS__", backend_apps).replace(
        "__TREND__", trend_svg(history)
    ).replace("__RUNS__", runs or '<tr><td colspan="6" class="muted">First run.</td></tr>').replace("__PROBLEMS__", problems).replace("__SLOWEST__", slowest).replace(
        "__CATEGORIES__", category_options
    ).replace("__DATA__", data)


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RandomFood test dashboard</title>
<style>
:root{--bg:#fffaf6;--surface:#fff;--text:#2b1b19;--muted:#6e5d5a;--border:#ecdcd8;--brand:#b3261e;--passed:#1b6f4a;--failed:#9b1c4b;--flaky:#8f5f12;--skipped:#6e5d5a;--tint-passed:#e3f1e9;--tint-failed:#f9e1ea;--tint-flaky:#faeed6;--tint-skipped:#efe8e5;--seg-passed:#3a9d6e;--seg-failed:#c2386d;--seg-flaky:#d9a02a;--seg-skipped:#b9aeaa}
@media (prefers-color-scheme:dark){:root{--bg:#1b1412;--surface:#261d1a;--text:#f4eae4;--muted:#b8a9a0;--border:#3b2d28;--brand:#ff8a65;--passed:#7bd3a0;--failed:#ff8fb3;--flaky:#f2c261;--skipped:#b8a9a0;--tint-passed:#1d3a2c;--tint-failed:#46202f;--tint-flaky:#40331a;--tint-skipped:#34292a;--seg-passed:#3a9d6e;--seg-failed:#d6527f;--seg-flaky:#d9a02a;--seg-skipped:#6e5d5a}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:1100px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:24px;margin:0}h2{font-size:17px;margin:32px 0 12px}
a{color:var(--brand)}code{font-family:ui-monospace,Consolas,monospace;font-size:13px}
.head{display:flex;flex-wrap:wrap;align-items:center;gap:12px;justify-content:space-between}
.meta,.muted{color:var(--muted);font-size:14px}
.badge{display:inline-flex;gap:4px;align-items:center;border-radius:99px;padding:1px 10px;font-size:13px;font-weight:600;white-space:nowrap}
.badge.passed{background:var(--tint-passed);color:var(--passed)}.badge.failed{background:var(--tint-failed);color:var(--failed)}.badge.flaky{background:var(--tint-flaky);color:var(--flaky)}.badge.skipped{background:var(--tint-skipped);color:var(--skipped)}
.status{display:flex;align-items:center;gap:10px;margin:16px 0;padding:14px 16px;border-radius:14px;border:1px solid var(--border);background:var(--surface);font-size:18px;font-weight:600}
.status.passed{border-left:6px solid var(--passed)}.status.failed{border-left:6px solid var(--failed)}.status.flaky{border-left:6px solid var(--flaky)}
dl.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin:0}
.kpi{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:10px 14px}
.kpi dt{font-size:13px;color:var(--muted)}.kpi dd{margin:0;font-size:22px;font-weight:700;white-space:nowrap}
.kpi.passed dd{color:var(--passed)}.kpi.failed dd{color:var(--failed)}.kpi.flaky dd{color:var(--flaky)}
.card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:6px 16px 10px;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--border);vertical-align:middle}
thead th{font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
tbody tr:last-child>*{border-bottom:none}
th[scope=row]{font-weight:500}.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.barcell{width:38%;min-width:120px}
.bar{display:flex;height:10px;border-radius:99px;overflow:hidden;background:var(--border)}
.seg.passed{background:var(--seg-passed)}.seg.failed{background:var(--seg-failed)}.seg.flaky{background:var(--seg-flaky)}.seg.skipped{background:var(--seg-skipped)}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr));gap:16px}
.trend{width:100%;height:auto}.trend .axis{font-size:11px;fill:var(--muted)}.l-rate{fill:none;stroke:var(--seg-passed);stroke-width:2.5}.l-time{fill:none;stroke:var(--muted);stroke-width:1.5;stroke-dasharray:4 3}
.dot.ok{fill:var(--seg-passed)}.dot.bad{fill:var(--seg-failed)}
details.problem{border:1px solid var(--border);border-radius:12px;background:var(--surface);margin:8px 0;padding:8px 12px}
details.problem summary{cursor:pointer}pre{white-space:pre-wrap;word-break:break-word;font:12.5px/1.45 ui-monospace,Consolas,monospace;background:var(--bg);border-radius:8px;padding:10px;max-height:320px;overflow:auto}
.ok-note{color:var(--passed);font-weight:600}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.filters input,.filters select{font:inherit;padding:6px 10px;border:1px solid var(--border);border-radius:10px;background:var(--surface);color:var(--text)}
.filters input{flex:1;min-width:200px}
.chip{font:inherit;border:1px solid var(--border);border-radius:99px;padding:4px 12px;background:var(--surface);color:var(--text);cursor:pointer}
.chip[aria-pressed=true]{background:var(--brand);border-color:var(--brand);color:var(--surface)}
:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
.name{max-width:520px;word-break:break-word}
@media (max-width:640px){.barcell{display:none}}
</style>
</head>
<body>
<main>
<header class="head">
  <div><h1>RandomFood test dashboard</h1><p class="meta">__META__</p></div>
</header>
<p class="status __OVERALL__" role="status">__BADGE__ __HEADLINE__</p>
<dl class="kpis" aria-label="Summary">__KPIS__</dl>

<h2>Test pyramid</h2>
<div class="card"><table><thead><tr><th>Layer</th><th class="num">Tests</th><th>Result</th><th class="num">Failed</th><th class="num">Time</th></tr></thead><tbody>__PYRAMID__</tbody></table></div>

<div class="grid2">
  <section><h2>Quality gates</h2><div class="card"><table><thead><tr><th>Check</th><th>Result</th><th class="num">Time</th></tr></thead><tbody>__GATES__</tbody></table></div></section>
  <section><h2>Browsers and devices (end-to-end)</h2><div class="card"><table><thead><tr><th>Project</th><th class="num">Tests</th><th>Result</th><th class="num">Failed/flaky</th><th class="num">Time</th></tr></thead><tbody>__BROWSERS__</tbody></table></div></section>
</div>

<h2>Failures and flaky tests</h2>
__PROBLEMS__

<h2>Trend</h2>
<div class="card">__TREND__</div>
<div class="card" style="margin-top:12px"><table><thead><tr><th>Run</th><th>Commit</th><th class="num">Passed</th><th class="num">Failed</th><th class="num">Flaky</th><th class="num">Duration</th></tr></thead><tbody>__RUNS__</tbody></table></div>

<div class="grid2">
  <section><h2>Backend by app</h2><div class="card"><table><thead><tr><th>App</th><th class="num">Tests</th><th>Result</th><th class="num">Failed</th><th class="num">Time</th></tr></thead><tbody>__APPS__</tbody></table></div></section>
  <section><h2>Slowest tests</h2><div class="card"><table><thead><tr><th>Test</th><th>Suite</th><th class="num">Time</th></tr></thead><tbody>__SLOWEST__</tbody></table></div></section>
</div>

<h2>All tests</h2>
<div class="filters" role="group" aria-label="Filter tests">
  <input id="q" type="search" placeholder="Search by name or file" aria-label="Search tests">
  <select id="cat" aria-label="Layer"><option value="">All layers</option>__CATEGORIES__</select>
  <button class="chip" data-status="failed" aria-pressed="false">Failed</button>
  <button class="chip" data-status="flaky" aria-pressed="false">Flaky</button>
  <button class="chip" data-status="skipped" aria-pressed="false">Skipped</button>
  <button class="chip" data-status="passed" aria-pressed="false">Passed</button>
</div>
<p class="muted" id="count" aria-live="polite"></p>
<div class="card"><table><thead><tr><th>Test</th><th>Layer</th><th>Project</th><th>Result</th><th class="num">Time</th></tr></thead><tbody id="rows"></tbody></table></div>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
(function(){
  var tests=JSON.parse(document.getElementById('data').textContent);
  var labels={passed:'Passed',failed:'Failed',flaky:'Flaky',skipped:'Skipped'},icons={passed:'✓',failed:'✗',flaky:'⚠',skipped:'–'};
  var rows=document.getElementById('rows'),q=document.getElementById('q'),cat=document.getElementById('cat'),count=document.getElementById('count');
  var active=new Set();
  function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
  rows.innerHTML=tests.map(function(t){
    var time=t.duration>=1000?(t.duration/1000).toFixed(1)+' s':Math.round(t.duration)+' ms';
    return '<tr data-s="'+t.status+'" data-c="'+esc(t.category)+'" data-t="'+esc((t.name+' '+t.file+' '+t.suite).toLowerCase())+'"><td class="name">'+esc(t.name)+'<div class="muted">'+esc(t.file)+'</div></td><td>'+esc(t.category)+'</td><td>'+esc(t.project||'–')+'</td><td><span class="badge '+t.status+'"><span aria-hidden="true">'+icons[t.status]+'</span> '+labels[t.status]+'</span></td><td class="num">'+time+'</td></tr>';
  }).join('');
  function apply(){
    var term=q.value.trim().toLowerCase(),shown=0;
    Array.prototype.forEach.call(rows.children,function(tr){
      var ok=(!term||tr.dataset.t.indexOf(term)>-1)&&(!cat.value||tr.dataset.c===cat.value)&&(!active.size||active.has(tr.dataset.s));
      tr.hidden=!ok;if(ok)shown++;
    });
    count.textContent=shown+' of '+tests.length+' tests shown';
  }
  q.addEventListener('input',apply);cat.addEventListener('change',apply);
  Array.prototype.forEach.call(document.querySelectorAll('.chip'),function(b){
    b.addEventListener('click',function(){
      var s=b.dataset.status;if(active.has(s)){active.delete(s)}else{active.add(s)}
      b.setAttribute('aria-pressed',active.has(s));apply();
    });
  });
  apply();
})();
</script>
</body>
</html>
"""


# --- Hauptprogramm -----------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description="Führt alle Tests aus und erzeugt test-report/index.html.")
    parser.add_argument("--only", help=f"nur diese Gruppen, kommagetrennt: {', '.join(GROUPS)}")
    parser.add_argument("--skip", help="diese Gruppen überspringen, kommagetrennt")
    parser.add_argument("--project", action="append", default=[], help="nur dieses Playwright-Projekt (mehrfach möglich), z. B. desktop")
    parser.add_argument("--render-only", action="store_true", help="nichts ausführen, das Dashboard aus den letzten Ergebnissen neu bauen")
    parser.add_argument("--no-history", action="store_true", help="den Lauf nicht in die Verlaufsliste aufnehmen")
    parser.add_argument("--open", action="store_true", help="das Dashboard danach im Browser öffnen")
    args = parser.parse_args()

    selected = [g for g in GROUPS if (not args.only or g in args.only.split(",")) and g not in (args.skip or "").split(",")]
    OUT.mkdir(exist_ok=True)
    started = dt.datetime.now()
    began = time.monotonic()
    tests: list[dict] = []

    if args.render_only:
        selected = []
        tests = read_pytest(OUT / "pytest.xml") + read_vitest(OUT / "vitest.json") + read_playwright(OUT / "playwright.json")
        previous = OUT / "checks.json"
        if previous.exists():
            tests = json.loads(previous.read_text(encoding="utf-8")) + tests
        if not tests:
            print("Keine früheren Ergebnisse in test-report/ gefunden. Erst ohne --render-only ausführen.")
            return 2
    else:
        if "checks" in selected:
            checks = run_checks()
            (OUT / "checks.json").write_text(json.dumps(checks), encoding="utf-8")
            tests += checks
        if "backend" in selected:
            tests += run_backend()
        if "frontend" in selected:
            tests += run_frontend()
        if "e2e" in selected:
            tests += run_e2e(args.project)

    seconds = time.monotonic() - began if selected else sum(t["duration"] for t in tests) / 1000
    summary = summarize(tests, started, seconds)
    history = update_history(summary, keep=bool(selected) and not args.no_history)
    page = render(tests, summary, history, selected or ["previous results"])
    (OUT / "index.html").write_text(page, encoding="utf-8")
    (OUT / "results.json").write_text(json.dumps({"summary": summary, "tests": tests}, ensure_ascii=False), encoding="utf-8")

    target = OUT / "index.html"
    print(f"\n{summary['passed']}/{summary['total']} passed, {summary['failed']} failed, {summary['flaky']} flaky, {summary['skipped']} skipped in {seconds_text(summary['seconds'])}")
    print(f"Dashboard: {target}")
    if args.open:
        webbrowser.open(target.as_uri())
    return 1 if summary["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
