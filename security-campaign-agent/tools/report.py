#!/usr/bin/env python3
"""Render a campaign's ledger.json + decisions.jsonl into a self-contained
HTML report — reuses the visual system from docs/design/complete-design.html
so a campaign report reads as part of the same series, not a different tool.

Usage:
    python tools/report.py <campaign-id> [--gym GYM_ID]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
MERMAID_JS_PATH = Path(__file__).resolve().parent / "vendor" / "mermaid.min.js"

CSS = """
:root {
  --paper: #eef1f5; --paper-panel: #e3e9ef; --sheet: #f4f6f8; --ink: #16222e;
  --ink-soft: #3a4856; --muted: #5e6b78; --rule: #2f5e7c; --rule-soft: rgba(47,94,124,0.32);
  --accent: #b0591f; --accent-soft: rgba(176,89,31,0.12); --accent2: #2f6b4a; --accent2-soft: rgba(47,107,74,0.12);
  --grid-line: rgba(47,94,124,0.12);
}
@media (prefers-color-scheme: dark) {
  :root { --paper: #0e1720; --paper-panel: #13202b; --sheet: #eef2f5; --ink: #dce4ea; --ink-soft: #b7c2cc;
    --muted: #8a96a3; --rule: #5b93b5; --rule-soft: rgba(91,147,181,0.35); --accent: #e0925a;
    --accent-soft: rgba(224,146,90,0.16); --accent2: #5fae85; --accent2-soft: rgba(95,174,133,0.16);
    --grid-line: rgba(91,147,181,0.14); }
}
* { box-sizing: border-box; }
body { margin: 0; background-color: var(--paper);
  background-image: linear-gradient(var(--grid-line) 1px, transparent 1px), linear-gradient(90deg, var(--grid-line) 1px, transparent 1px);
  background-size: 28px 28px; color: var(--ink);
  font-family: Charter, "Iowan Old Style", "Source Serif 4", Georgia, serif; font-size: 17px; line-height: 1.65; }
main { max-width: 900px; margin: 0 auto; padding: 3rem 1.5rem 5rem; }
.eyebrow { font-family: ui-monospace, "SF Mono", monospace; font-size: 0.72rem; letter-spacing: 0.14em;
  text-transform: uppercase; color: var(--accent); font-weight: 600; margin: 0 0 0.9rem; }
h1 { font-family: ui-monospace, "SF Mono", monospace; font-weight: 700; font-size: clamp(1.6rem, 4vw, 2.2rem);
  margin: 0 0 0.6rem; color: var(--ink); }
p.sub { max-width: 62ch; color: var(--ink-soft); font-size: 1.05rem; margin: 0 0 1.5rem; }
.title-block { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1.5px solid var(--rule); border-bottom: 1px solid var(--rule-soft); margin-bottom: 2.5rem; }
.title-block dl { margin: 0; padding: 0.6rem 1rem 0.7rem 0; border-left: 1px solid var(--rule-soft); }
.title-block dl:first-child { padding-left: 0; border-left: none; }
.title-block dt { font-family: ui-monospace, monospace; font-size: 0.62rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--muted); margin-bottom: 0.25rem; }
.title-block dd { margin: 0; font-family: ui-monospace, monospace; font-size: 0.85rem; color: var(--ink); }
h2 { font-family: ui-monospace, monospace; font-weight: 700; font-size: 1.3rem; margin: 2.5rem 0 1rem; padding-bottom: 0.5rem; border-bottom: 1px solid var(--rule-soft); }
.status-card { margin: 1rem 0 2rem; border: 1px solid var(--rule-soft); background: var(--paper-panel); padding: 1.25rem 1.4rem; }
.status-badge { font-family: ui-monospace, monospace; font-size: 0.75rem; padding: 0.3em 0.8em; border-radius: 999px; display: inline-flex; align-items: center; gap: 0.4em; }
.status-badge.pass { color: var(--accent2); background: var(--accent2-soft); border: 1px solid currentColor; }
.status-badge.fail { color: var(--accent); background: var(--accent-soft); border: 1px solid currentColor; }
.stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 1rem; margin-top: 1rem; }
.stat-label { display: block; font-family: ui-monospace, monospace; font-size: 0.62rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin-bottom: 0.25rem; }
.stat-value { font-family: ui-monospace, monospace; font-size: 1.1rem; color: var(--ink); font-variant-numeric: tabular-nums; }
.panel { margin: 1.5rem 0; border: 1px solid var(--rule-soft); background: var(--sheet); }
.panel-caption { padding: 0.5rem 0.9rem; border-bottom: 1px solid var(--rule-soft); font-family: ui-monospace, monospace; font-size: 0.68rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--rule); }
.diagram-body { padding: 1rem; overflow-x: auto; cursor: zoom-in; }
table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
th, td { text-align: left; padding: 0.55rem 0.8rem; border-bottom: 1px solid var(--rule-soft); vertical-align: top; }
th { font-family: ui-monospace, monospace; font-size: 0.62rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); }
td code, code { font-family: ui-monospace, monospace; font-size: 0.85em; background: var(--paper-panel); padding: 0.1em 0.35em; border-radius: 2px; }
a { color: var(--rule); }
.pill { display: inline-flex; align-items: center; gap: 0.35em; font-family: ui-monospace, monospace; font-size: 0.72rem; padding: 0.15em 0.55em; border-radius: 999px; border: 1px solid currentColor; white-space: nowrap; }
.pill::before { content: ""; width: 0.5em; height: 0.5em; border-radius: 999px; background: currentColor; }
.pill--confirmed, .pill--audited { color: var(--accent2); background: var(--accent2-soft); }
.pill--refuted, .pill--muted { color: var(--muted); background: var(--paper-panel); }
.pill--pending { color: var(--accent); background: var(--accent-soft); border-style: dashed; }
.pill--disputed { color: var(--accent); background: var(--accent-soft); }
.lightbox-overlay { position: fixed; inset: 0; z-index: 1000; display: flex; align-items: center; justify-content: center; background: rgba(10,16,22,0.78); padding: 2rem; opacity: 0; pointer-events: none; transition: opacity .15s; }
.lightbox-overlay.open { opacity: 1; pointer-events: auto; }
.lightbox-content { position: relative; background: var(--sheet); border: 1px solid var(--rule); max-width: 95vw; max-height: 95vh; overflow: auto; padding: 2.5rem 2rem 2rem; }
.lightbox-close { position: absolute; top: 0.5rem; right: 0.5rem; width: 2.2rem; height: 2.2rem; border: 1px solid var(--rule-soft); background: var(--paper-panel); cursor: pointer; font-family: ui-monospace, monospace; }
"""

LIGHTBOX_JS = """
(function () {
  var overlay = document.getElementById('lightbox');
  var inner = overlay.querySelector('.lightbox-inner');
  var closeBtn = overlay.querySelector('.lightbox-close');
  function open(svg) {
    inner.innerHTML = '';
    var clone = svg.cloneNode(true);
    clone.removeAttribute('height'); clone.style.width = 'min(1400px, 90vw)'; clone.style.height = 'auto';
    inner.appendChild(clone);
    overlay.classList.add('open'); document.body.style.overflow = 'hidden';
  }
  function close() { overlay.classList.remove('open'); document.body.style.overflow = ''; inner.innerHTML = ''; }
  overlay.addEventListener('click', function (e) { if (e.target === overlay) close(); });
  closeBtn.addEventListener('click', close);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  function wire(c) {
    var svg = c.querySelector('svg');
    if (svg && !c.dataset.wired) { c.dataset.wired = 'true'; c.addEventListener('click', function () { open(c.querySelector('svg')); }); }
  }
  document.querySelectorAll('.diagram-body').forEach(function (c) { wire(c); new MutationObserver(function () { wire(c); }).observe(c, { childList: true, subtree: true }); });
})();
"""


def load(path: Path) -> Any:
    with path.open() as f:
        return json.load(f)


def load_decisions(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def audit_pill(h: dict) -> str:
    a = (h.get("audit") or {}).get("status", "pending")
    label = {"audited-confirmed": "audited", "pending": "pending audit", "disputed": "disputed",
             "not-independently-testable": "not testable"}.get(a, a)
    cls = {"audited-confirmed": "audited", "pending": "pending", "disputed": "disputed"}.get(a, "muted")
    return f'<span class="pill pill--{cls}">{label}</span>'


def status_pill(status: str) -> str:
    return f'<span class="pill pill--{status}">{status}</span>'


def node_label(h: dict) -> str:
    astatus = (h.get("audit") or {}).get("status", "pending")
    return f"{h['id']}: {h.get('class', '?')}\n{h['status']} / {astatus}"


def mermaid_hypothesis_graph(hypotheses: list[dict]) -> str:
    has_chaining = any(h.get("spawned_hypotheses") for h in hypotheses) or any(h.get("parent") for h in hypotheses)
    direction = "TD" if has_chaining else "LR"
    lines = [f"flowchart {direction}"]
    for h in hypotheses:
        lines.append(f'  {h["id"]}["{node_label(h)}"]')
    if has_chaining:
        for h in hypotheses:
            for child in h.get("spawned_hypotheses", []):
                lines.append(f'  {h["id"]} --> {child}')
    return "\n".join(lines)


def render(campaign_id: str, ledger: dict, decisions: list[dict], score_line: str | None) -> str:
    hyps = ledger["hypotheses"]
    counts = {}
    audit_counts = {}
    for h in hyps:
        counts[h["status"]] = counts.get(h["status"], 0) + 1
        if h["status"] == "confirmed":
            a = (h.get("audit") or {}).get("status", "pending")
            audit_counts[a] = audit_counts.get(a, 0) + 1

    def evidence_links(h: dict) -> str:
        parts = []
        if h.get("evidence_ref"):
            fname = h["evidence_ref"].split("/")[-1]
            parts.append(f'<a href="evidence/{fname}">verifier</a>')
        audit_ref = (h.get("audit") or {}).get("evidence_ref")
        if audit_ref:
            fname = audit_ref.split("/")[-1]
            parts.append(f'<a href="evidence/{fname}">auditor</a>')
        return " · ".join(parts) if parts else "—"

    findings_rows = "\n".join(
        f"<tr><td><code>{h['id']}</code></td><td>{h.get('class', '—')}</td><td>{h.get('location', '—')}</td>"
        f"<td>{status_pill(h['status'])}</td><td>{audit_pill(h)}</td>"
        f"<td>{evidence_links(h)}</td></tr>"
        for h in hyps
    )

    decision_rows = "\n".join(
        f"<tr><td>{d.get('round', '—')}</td><td><code>{d.get('decision_type', '—')}</code></td>"
        f"<td>{json.dumps({k: v for k, v in d.items() if k not in ('round', 'decision_type', 'ts')})}</td></tr>"
        for d in decisions
    )

    pass_class = "pass" if score_line and "PASS" in score_line else "fail"
    mermaid_js = MERMAID_JS_PATH.read_text() if MERMAID_JS_PATH.exists() else ""
    mermaid_init = "if (window.mermaid) { window.mermaid.initialize({ startOnLoad: true, theme: 'base' }); }"

    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>Campaign report — {campaign_id}</title>
<style>{CSS}</style>
<script>{mermaid_js}</script>
<script>{mermaid_init}</script>
</head><body><main>
<p class="eyebrow">Campaign Report</p>
<h1>{campaign_id}</h1>
<p class="sub">{ledger['goal']['statement']}</p>
<div class="title-block">
  <dl><dt>Target</dt><dd>{ledger.get('target', '?')}</dd></dl>
  <dl><dt>Goal type</dt><dd>{ledger['goal'].get('type', '?')}</dd></dl>
  <dl><dt>Hypotheses</dt><dd>{len(hyps)}</dd></dl>
  <dl><dt>Decisions logged</dt><dd>{len(decisions)}</dd></dl>
</div>

<div class="status-card">
  <span class="status-badge {pass_class}">{score_line or 'not scored yet'}</span>
  <div class="stat-grid">
    {''.join(f'<div><span class="stat-label">{s}</span><span class="stat-value">{c}</span></div>' for s, c in counts.items())}
  </div>
  <div class="stat-grid" style="margin-top:0.5rem;">
    {''.join(f'<div><span class="stat-label">audit: {s}</span><span class="stat-value">{c}</span></div>' for s, c in audit_counts.items())}
  </div>
</div>

<h2>Hypothesis flow</h2>
<div class="panel">
  <div class="panel-caption">the actual chain for this campaign — not a template</div>
  <div class="diagram-body"><pre class="mermaid">
%%{{init: {{"theme":"base","themeVariables":{{"primaryColor":"#e3e9ef","primaryBorderColor":"#2f5e7c","primaryTextColor":"#16222e","lineColor":"#2f5e7c","tertiaryColor":"#f4f6f8","fontFamily":"ui-monospace, monospace","fontSize":"13px"}}}}}}%%
{mermaid_hypothesis_graph(hyps)}
  </pre></div>
</div>

<h2>Findings vs. known issues</h2>
<div class="panel">
  <table>
    <thead><tr><th>ID</th><th>Class</th><th>Location</th><th>Status</th><th>Audit</th><th>Evidence</th></tr></thead>
    <tbody>{findings_rows}</tbody>
  </table>
</div>

<h2>Decision log ({len(decisions)} entries)</h2>
<div class="panel">
  <table>
    <thead><tr><th>Round</th><th>Type</th><th>Detail</th></tr></thead>
    <tbody>{decision_rows}</tbody>
  </table>
</div>

<div class="lightbox-overlay" id="lightbox"><div class="lightbox-content"><button class="lightbox-close">&times;</button><div class="lightbox-inner"></div></div></div>
</main>
<script>{LIGHTBOX_JS}</script>
</body></html>"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("campaign_id")
    parser.add_argument("--gym", default=None)
    args = parser.parse_args()

    campaign_dir = REPO_ROOT / "security" / "campaigns" / args.campaign_id
    ledger = load(campaign_dir / "ledger.json")
    decisions = load_decisions(campaign_dir / "decisions.jsonl")

    score_line = None
    if args.gym:
        import subprocess
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "score.py"), args.gym, args.campaign_id],
            capture_output=True, text=True,
        )
        for line in result.stdout.splitlines():
            if "audited-confirmed" in line or "PASS" in line:
                score_line = line.strip()

    html = render(args.campaign_id, ledger, decisions, score_line)
    out_path = campaign_dir / "report.html"
    out_path.write_text(html)
    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
