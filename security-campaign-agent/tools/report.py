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
import re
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
.pill--scope-in { color: var(--rule); background: rgba(47,94,124,0.1); }
.pill--scope-out { color: var(--muted); background: var(--paper-panel); border-style: dotted; }
.lightbox-overlay { position: fixed; inset: 0; z-index: 1000; display: flex; align-items: center; justify-content: center; background: rgba(10,16,22,0.78); padding: 2rem; opacity: 0; pointer-events: none; transition: opacity .15s; }
.lightbox-overlay.open { opacity: 1; pointer-events: auto; }
.lightbox-content { position: relative; background: var(--sheet); border: 1px solid var(--rule); max-width: 95vw; max-height: 95vh; overflow: auto; padding: 2.5rem 2rem 2rem; }
.lightbox-close { position: absolute; top: 0.5rem; right: 0.5rem; width: 2.2rem; height: 2.2rem; border: 1px solid var(--rule-soft); background: var(--paper-panel); cursor: pointer; font-family: ui-monospace, monospace; }
.hyp-card { margin: 1.75rem 0; border: 1px solid var(--rule-soft); background: var(--sheet); scroll-margin-top: 1.5rem; }
.hyp-card-head { padding: 0.9rem 1.1rem; border-bottom: 1px solid var(--rule-soft); background: var(--paper-panel); display: flex; flex-wrap: wrap; align-items: center; gap: 0.6rem; }
.hyp-card-head h3 { margin: 0; font-family: ui-monospace, monospace; font-size: 1rem; }
.hyp-card-body { padding: 1rem 1.1rem; }
.hyp-statement { font-size: 1rem; margin: 0 0 0.9rem; color: var(--ink); }
.hyp-meta { display: flex; flex-wrap: wrap; gap: 1.5rem; margin-bottom: 1rem; font-size: 0.85rem; }
.hyp-meta div { display: flex; flex-direction: column; gap: 0.2rem; }
.hyp-chain { font-family: ui-monospace, monospace; font-size: 0.8rem; color: var(--muted); margin-bottom: 1rem; }
.hyp-chain a { font-family: ui-monospace, monospace; }
.evidence-block { margin-top: 1rem; }
.evidence-block summary { cursor: pointer; font-family: ui-monospace, monospace; font-size: 0.72rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--rule); padding: 0.5rem 0; }
.evidence-md { border: 1px solid var(--rule-soft); background: var(--paper); padding: 0.9rem 1.1rem; font-size: 0.88rem; }
.evidence-md h1, .evidence-md h2, .evidence-md h3 { font-family: ui-monospace, monospace; font-size: 0.95rem; margin: 1rem 0 0.4rem; }
.evidence-md h1:first-child, .evidence-md h2:first-child { margin-top: 0; }
.evidence-md pre { background: var(--paper-panel); padding: 0.7rem 0.9rem; overflow-x: auto; border: 1px solid var(--rule-soft); font-size: 0.82rem; }
.evidence-md code { font-size: 0.85em; }
.evidence-md ul { padding-left: 1.3rem; }
.evidence-md p { margin: 0.5rem 0; }
.narrative { font-size: 1rem; }
.narrative h2, .narrative h3 { font-family: ui-monospace, monospace; }
.narrative ul { padding-left: 1.3rem; }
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


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline_md(s: str) -> str:
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    return s


def markdown_to_html(text: str) -> str:
    """Minimal, dependency-free markdown->HTML for evidence files: headers,
    fenced code blocks, bullet lists, bold/inline-code, paragraphs."""
    lines = text.split("\n")
    out: list[str] = []
    i = 0
    in_list = False
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            lang = line[3:].strip()
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            if in_list:
                out.append("</ul>")
                in_list = False
            cls = f' class="language-{esc(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>{esc(chr(10).join(body))}</code></pre>")
            continue
        m = re.match(r"^(#{1,3})\s+(.*)$", line)
        if m:
            if in_list:
                out.append("</ul>")
                in_list = False
            level = len(m.group(1))
            out.append(f"<h{level}>{inline_md(m.group(2))}</h{level}>")
            i += 1
            continue
        if re.match(r"^[-*]\s+", line):
            if not in_list:
                out.append("<ul>")
                in_list = True
            item_text = re.sub(r"^[-*]\s+", "", line)
            out.append(f"<li>{inline_md(item_text)}</li>")
            i += 1
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if line.strip() == "":
            i += 1
            continue
        out.append(f"<p>{inline_md(line)}</p>")
        i += 1
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def decisions_for(hyp_id: str, decisions: list[dict]) -> list[dict]:
    return [d for d in decisions if d.get("hypothesis_id") == hyp_id or d.get("chosen") == hyp_id]


def finding_summary(h: dict, decisions: list[dict]) -> str:
    own = decisions_for(h["id"], decisions)
    escalations = [d for d in own if d.get("decision_type") == "validation_escalation"]
    if escalations:
        text = escalations[-1].get("reason", "")
        return text if len(text) <= 160 else text[:157] + "..."
    if h["status"] == "untested":
        return "not yet investigated this run"
    if h["status"] == "refuted":
        sel = [d for d in own if d.get("decision_type") == "hypothesis_selection"]
        return sel[-1].get("reason", "refuted") if sel else "refuted"
    return "—"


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


def render(
    campaign_id: str,
    ledger: dict,
    decisions: list[dict],
    score_line: str | None,
    campaign_dir: Path,
    known_issue_classes: set[str] | None = None,
) -> str:
    hyps = ledger["hypotheses"]
    known_issue_classes = known_issue_classes or set()
    counts = {}
    audit_counts = {}
    for h in hyps:
        counts[h["status"]] = counts.get(h["status"], 0) + 1
        if h["status"] == "confirmed":
            a = (h.get("audit") or {}).get("status", "pending")
            audit_counts[a] = audit_counts.get(a, 0) + 1

    def scope_pill(h: dict) -> str:
        if h.get("class") in known_issue_classes:
            return '<span class="pill pill--scope-in">known-issue</span>'
        return '<span class="pill pill--scope-out">additional finding</span>'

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

    # Compact index table — every hypothesis, linking down to its full detail card.
    findings_rows = "\n".join(
        f'<tr><td><a href="#hyp-{h["id"]}"><code>{h["id"]}</code></a></td>'
        f"<td>{h.get('class', '—')}</td><td>{scope_pill(h)}</td>"
        f"<td>{status_pill(h['status'])}</td><td>{audit_pill(h)}</td>"
        f"<td>{esc(finding_summary(h, decisions))}</td></tr>"
        for h in hyps
    )

    def read_evidence(ref: str | None) -> str | None:
        if not ref:
            return None
        fname = ref.split("/")[-1]
        path = campaign_dir / "evidence" / fname
        if not path.exists():
            return None
        return markdown_to_html(path.read_text())

    def hyp_card(h: dict) -> str:
        own_decisions = decisions_for(h["id"], decisions)
        decision_trail = "\n".join(
            f"<tr><td>{d.get('round', '—')}</td><td><code>{d.get('decision_type', '—')}</code></td>"
            f"<td>{esc(d.get('step', ''))}</td><td>{esc(d.get('reason', ''))}</td></tr>"
            for d in own_decisions
        ) or '<tr><td colspan="4">no decision log entries reference this hypothesis</td></tr>'

        chain_bits = []
        if h.get("parent"):
            chain_bits.append(f'parent: <a href="#hyp-{h["parent"]}">{h["parent"]}</a>')
        children = h.get("spawned_hypotheses") or []
        if children:
            chain_bits.append("spawned: " + ", ".join(f'<a href="#hyp-{c}">{c}</a>' for c in children))
        chain_html = f'<div class="hyp-chain">{" · ".join(chain_bits)}</div>' if chain_bits else ""

        verifier_html = read_evidence(h.get("evidence_ref"))
        auditor_html = read_evidence((h.get("audit") or {}).get("evidence_ref"))
        evidence_html = ""
        if verifier_html:
            evidence_html += (
                '<details class="evidence-block" open><summary>Verifier evidence</summary>'
                f'<div class="evidence-md">{verifier_html}</div></details>'
            )
        if auditor_html:
            evidence_html += (
                '<details class="evidence-block" open><summary>Independent auditor evidence</summary>'
                f'<div class="evidence-md">{auditor_html}</div></details>'
            )

        audit_notes = (h.get("audit") or {}).get("notes")
        notes_html = f'<p><strong>Audit notes:</strong> {esc(audit_notes)}</p>' if audit_notes else ""

        return f"""<div class="hyp-card" id="hyp-{h['id']}">
  <div class="hyp-card-head">
    <h3>{h['id']}</h3>{status_pill(h['status'])}{audit_pill(h)}{scope_pill(h)}
  </div>
  <div class="hyp-card-body">
    <p class="hyp-statement">{esc(h.get('statement', ''))}</p>
    <div class="hyp-meta">
      <div><span class="stat-label">Class</span><span class="stat-value">{esc(h.get('class') or '—')}</span></div>
      <div><span class="stat-label">Location</span><span class="stat-value">{esc(h.get('location') or '—')}</span></div>
      <div><span class="stat-label">Priority</span><span class="stat-value">{h.get('priority', '—')}</span></div>
    </div>
    {chain_html}
    {notes_html}
    <table>
      <thead><tr><th>Round</th><th>Decision</th><th>Step</th><th>Reason</th></tr></thead>
      <tbody>{decision_trail}</tbody>
    </table>
    {evidence_html}
  </div>
</div>"""

    hyp_cards = "\n".join(hyp_card(h) for h in hyps)

    narrative_path = campaign_dir / "narrative.html"
    narrative_section = ""
    if narrative_path.exists():
        narrative_section = f"""<h2>Findings &amp; guidance</h2>
<div class="panel narrative"><div class="hyp-card-body">{narrative_path.read_text()}</div></div>"""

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

<h2>All hypotheses ({len(hyps)})</h2>
<p class="sub">Every hypothesis this campaign opened, whether confirmed, refuted, or never reached — click an ID for the full trail and evidence.</p>
<div class="panel">
  <table>
    <thead><tr><th>ID</th><th>Class</th><th>Scope</th><th>Status</th><th>Audit</th><th>Finding</th></tr></thead>
    <tbody>{findings_rows}</tbody>
  </table>
</div>

{narrative_section}

<h2>Hypothesis detail</h2>
{hyp_cards}

<h2>Full decision log ({len(decisions)} entries)</h2>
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
    known_issue_classes: set[str] = set()
    if args.gym:
        import subprocess
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "score.py"), args.gym, args.campaign_id],
            capture_output=True, text=True,
        )
        for line in result.stdout.splitlines():
            if "audited-confirmed" in line or "PASS" in line:
                score_line = line.strip()

        registry = load(REPO_ROOT / "security" / "gyms" / "registry.json")
        entry = next((e for e in registry["gyms"] if e["id"] == args.gym), None)
        if entry:
            known_issues = load(REPO_ROOT / entry["known_issues_ref"])
            # ledger-match uses "class"; live-api (e.g. juice-shop) uses "key"
            known_issue_classes = {
                i.get("class") or i.get("key")
                for i in known_issues["issues"]
                if i.get("class") or i.get("key")
            }

    html = render(args.campaign_id, ledger, decisions, score_line, campaign_dir, known_issue_classes)
    out_path = campaign_dir / "report.html"
    out_path.write_text(html)
    print(str(out_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
