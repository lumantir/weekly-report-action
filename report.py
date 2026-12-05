#!/usr/bin/env python3
"""Lumantir weekly world risk report.

Reads the live numbers from Lumantir and writes a Markdown report (WORLD-RISK.md by default).
Standard library only, so it runs on any GitHub-hosted runner without installing anything.

    python report.py --output WORLD-RISK.md [--base-url https://lumantir.com]

Optional: set LUMANTIR_API_KEY (a `lum_...` key from https://lumantir.com/agente/) to add the
world life levels and the conflict hot spots to the report.

Exit code 1 (and the file is left untouched) when Lumantir cannot be reached or returns no numbers.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

SITE = "https://lumantir.com"
HISTORY_START = "<!-- lumantir:history:start -->"
HISTORY_END = "<!-- lumantir:history:end -->"
HISTORY_WEEKS = 12
USER_AGENT = "lumantir-weekly-report-action/1"


class ReportError(Exception):
    pass


def fetch_json(url: str, key: str | None = None, timeout: int = 30) -> dict:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
        raise ReportError(f"could not read {url.split('?')[0]}: {e}") from None
    if not isinstance(data, dict):
        raise ReportError(f"unexpected answer from {url.split('?')[0]}")
    return data


# ------------------------------------------------------------------ formatting
def n(v) -> str:
    return f"{int(round(v)):,}" if isinstance(v, (int, float)) else "—"


def pct(v) -> str:
    if not isinstance(v, (int, float)):
        return ""
    return f"{'↑' if v > 0 else '↓' if v < 0 else '•'} {abs(v):.1f}%"


def money(v) -> str:
    if not isinstance(v, (int, float)):
        return "—"
    return f"${v:,.0f}" if v >= 1000 else f"${v:,.2f}"


def ago(d: dict) -> str:
    """" (last seen 2d ago)" when the number is the last one seen, not a live one."""
    s = d.get("age_s") if isinstance(d, dict) else None
    if not isinstance(s, (int, float)):
        return ""
    s = int(s)
    return f" (last seen {s // 60}m ago)" if s < 3600 else f" (last seen {s // 3600}h ago)" if s < 48 * 3600 else f" (last seen {s // 86400}d ago)"


def risk_text(r: dict | None) -> str:
    if not r or not isinstance(r.get("score"), (int, float)):
        return "—"
    return f"**{r['score']:.1f} / 10**" + (f" ({r['level']})" if r.get("level") else "")


def has_numbers(s: dict) -> bool:
    return bool((s.get("world_risk") or {}).get("score") or s.get("ships_live") or s.get("aircraft_live") or s.get("conflicts_active"))


def history_rows(old: str) -> list[str]:
    """The table rows kept between the history markers of the previous report."""
    if HISTORY_START not in old or HISTORY_END not in old:
        return []
    block = old.split(HISTORY_START, 1)[1].split(HISTORY_END, 1)[0]
    return [ln for ln in block.splitlines() if ln.startswith("| 2")]


def history_row(day: str, s: dict) -> str:
    r = s.get("world_risk") or {}
    hz = s.get("hormuz") or {}
    io = s.get("internet_outages") or {}
    b = s.get("bitcoin") or {}
    score = f"{r['score']:.1f}" if isinstance(r.get("score"), (int, float)) else "—"
    return (f"| {day} | {score} | {n(s.get('conflicts_active'))} | {n(s.get('ships_live'))} | {n(hz.get('waiting'))} | "
            f"{n(io.get('countries')) if 'countries' in io else '—'} | {money(b.get('usd'))} |")


def render(s: dict, extra: dict | None, old: str, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    day = now.strftime("%Y-%m-%d")
    r = s.get("world_risk") or {}
    hz = s.get("hormuz") or {}
    io = s.get("internet_outages") or {}
    b = s.get("bitcoin") or {}
    out = [
        "# World risk report",
        "",
        f"[![World risk]({SITE}/badge/world-risk.svg)]({SITE}) "
        f"[![Countries in conflict]({SITE}/badge/conflicts.svg)]({SITE}) "
        f"[![Ships live]({SITE}/badge/ships-live.svg)]({SITE})",
        "",
        f"Week of **{day}** · generated {now.strftime('%Y-%m-%d %H:%M')} UTC from live data by [Lumantir]({SITE}).",
        "",
        "## This week",
        "",
        "| | Now |",
        "|---|---|",
        f"| World risk | {risk_text(r)} |",
    ]
    if r.get("lights"):
        out.append(f"| Alert lights | {r.get('red', 0)} red · {r.get('amber', 0)} amber · {r['lights'] - r.get('red', 0) - r.get('amber', 0)} green |")
    out += [
        f"| Countries in conflict | {n(s.get('conflicts_active'))} |",
        f"| Ships live at sea | {n(s.get('ships_live'))} |",
        f"| Aircraft in the air | {n(s.get('aircraft_live'))} |",
    ]
    if hz.get("waiting"):
        out.append(f"| Ships waiting at Hormuz | {n(hz['waiting'])}{ago(hz)} |")
    out += [
        f"| Internet outages | {(n(io['countries']) + ' countries') if io.get('countries') else ('none' if 'countries' in io else '—')} |",
        f"| Bitcoin | {money(b.get('usd'))} {pct(b.get('change_pct'))} |",
    ]
    markets = [m for m in s.get("markets") or [] if isinstance(m, dict) and m.get("name") and m.get("name") != "Bitcoin"]
    if markets:
        out += ["", "## Markets", "", "| | Price | Day |", "|---|---|---|"]
        out += [f"| {m['name']} | {money(m.get('price')) if m.get('currency') == 'USD' else n(m.get('price'))} | {pct(m.get('change_pct'))} |"
                for m in markets[:5]]
    straits = [x for x in s.get("straits") or [] if isinstance(x, dict) and x.get("ships")]
    if straits:
        out += ["", "## Straits", "", "| | Ships | Waiting | Tankers |", "|---|---|---|---|"]
        out += [f"| {x.get('name')}{ago(x)} | {n(x.get('ships'))} | {n(x.get('waiting'))} | {n(x.get('tankers'))} |"
                for x in sorted(straits, key=lambda x: -x["ships"])]
    if extra:
        levels = extra.get("levels") or []
        if levels:
            out += ["", "## Life levels (world)", "", "1 = among the calmest moments on record, 10 = among the worst.", "",
                    "| | Level | |", "|---|---|---|"]
            out += [f"| {lv['name']} | {lv['level']}/10 | {lv.get('label') or ''} |" for lv in levels]
        hot = extra.get("hot_spots") or []
        if hot:
            out += ["", "## Conflict hot spots", "", "| | Deaths last month |", "|---|---|"]
            out += [f"| {h['name']} | {n(h.get('deaths'))} |" for h in hot]
    rows = [history_row(day, s)] + [ln for ln in history_rows(old) if not ln.startswith(f"| {day} ")]
    out += [
        "", "## Past weeks", "",
        HISTORY_START,
        "| Week | World risk | Countries in conflict | Ships live | Waiting at Hormuz | Internet outages | Bitcoin |",
        "|---|---|---|---|---|---|---|",
        *rows[:HISTORY_WEEKS],
        HISTORY_END,
        "",
        "---",
        f"Live map of ships, aircraft, conflicts and markets: [lumantir.com]({SITE}) · "
        "report by [lumantir/weekly-report-action](https://github.com/lumantir/weekly-report-action)",
        "",
    ]
    return "\n".join(out)


# ------------------------------------------------------------------ the optional keyed part
_LEVEL_NAMES = {"guerra": "War", "calor": "Heat", "co2": "CO₂", "terremotos": "Earthquakes", "medo": "Market fear",
                "hackers": "Cyberattacks", "dengue": "Dengue", "violencia": "Violence", "inflacao": "Inflation", "dolar": "Dollar"}


def keyed_extra(base: str, key: str) -> dict:
    """Two calls with the key: world life levels and conflict hot spots. Whitelisted fields only."""
    extra: dict = {}
    w = fetch_json(f"{base}/api/v1/estado_do_mundo?lingua=en", key)
    items = ((w.get("niveis_da_vida") or {}).get("itens")) or []
    extra["levels"] = [{"name": _LEVEL_NAMES.get(str(i.get("id")), str(i.get("id") or "").title()), "level": i.get("nivel"),
                        "label": re.sub(r"[|\n]", " ", str(i.get("rotulo") or ""))[:40]}
                       for i in items if i.get("onde") in ("mundo", "world", None) and isinstance(i.get("nivel"), (int, float))][:8]
    g = fetch_json(f"{base}/api/v1/guerras?lingua=en", key)
    extra["hot_spots"] = [{"name": re.sub(r"[|\n]", " ", str(q.get("nome") or ""))[:40], "deaths": q.get("mortes_no_ultimo_mes")}
                          for q in (g.get("pontos_quentes") or [])[:8] if q.get("nome")]
    return extra


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write the Lumantir weekly world risk report.")
    ap.add_argument("--output", default=os.environ.get("INPUT_OUTPUT") or "WORLD-RISK.md")
    ap.add_argument("--base-url", default=os.environ.get("LUMANTIR_BASE_URL") or SITE)
    a = ap.parse_args(argv)
    base = a.base_url.rstrip("/")
    key = (os.environ.get("LUMANTIR_API_KEY") or "").strip() or None
    try:
        summary = fetch_json(f"{base}/badge/summary.json")
        if not has_numbers(summary):
            raise ReportError("Lumantir is still updating its numbers; try again later")
        extra = None
        if key:
            try:
                extra = keyed_extra(base, key)
            except ReportError as e:
                print(f"::warning::keyed part skipped: {e}")
    except ReportError as e:
        print(f"::error::{e}")
        return 1
    try:
        with open(a.output, encoding="utf-8") as f:
            old = f.read()
    except OSError:
        old = ""
    text = render(summary, extra, old)
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    with open(a.output, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    r = summary.get("world_risk") or {}
    print(f"wrote {a.output}: world risk {r.get('score')}/10")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"world-risk={r.get('score') or ''}\nreport={a.output}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
