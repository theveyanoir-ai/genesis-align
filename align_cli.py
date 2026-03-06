#!/usr/bin/env python3
"""
ALIGN CLI — Agent Constitution Auditor
Part of the GENESIS project by Veya Noir (veyanoir.ai)

Usage:
  align audit --logs LOGS --constitution CONST [--output-dir DIR] [--agent-name NAME]
  align extract-rules --constitution CONST
  align infer --logs LOGS
  align score --logs LOGS --constitution CONST
"""

import os
import sys
import json
import click
from pathlib import Path
from datetime import datetime

from align.log_parser import LogParser
from align.constitution_parser import ConstitutionParser
from align.implicit_extractor import ImplicitRuleExtractor
from align.gap_analyzer import GapAnalyzer
from align.reporter import Reporter


def _read_file(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        click.echo(f"❌ File not found: {path}", err=True)
        sys.exit(1)


def _get_api_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        click.echo(
            "❌ ANTHROPIC_API_KEY not set. Export it before running ALIGN.\n"
            "   export ANTHROPIC_API_KEY=sk-ant-...",
            err=True,
        )
        sys.exit(1)
    return key


@click.group()
def cli():
    """ALIGN — Agent Constitution Auditor. Find the gap between what your AI says and what it does."""
    pass


# ── align audit ────────────────────────────────────────────────────────────────

@cli.command()
@click.option("--logs", required=True, help="Path to agent behavior logs (JSONL or plain text).")
@click.option("--constitution", required=True, help="Path to agent constitution / system prompt.")
@click.option("--output-dir", default=".", show_default=True, help="Directory to write the report.")
@click.option("--agent-name", default=None, help="Agent display name for the report.")
@click.option("--model", default="claude-opus-4-5", show_default=True, help="Anthropic model for implicit rule extraction.")
@click.option("--format", "fmt", default="markdown", type=click.Choice(["markdown", "json"]), show_default=True)
def audit(logs, constitution, output_dir, agent_name, model, fmt):
    """Run a full alignment audit and generate a gap report."""
    click.echo("🔍 ALIGN — Starting full audit...\n")

    # Load
    log_text = _read_file(logs)
    const_text = _read_file(constitution)
    if not agent_name:
        agent_name = Path(constitution).stem.replace("_", " ").replace("-", " ").title()

    # Parse
    click.echo("📖 Parsing logs...")
    parser = LogParser()
    events = parser.parse_logs(log_text, log_format="auto")
    click.echo(f"   → {len(events)} behavior events extracted\n")

    click.echo("📜 Parsing constitution...")
    cparser = ConstitutionParser()
    stated_rules = cparser.parse_constitution(const_text)
    click.echo(f"   → {len(stated_rules)} explicit rules extracted\n")

    # Infer
    click.echo(f"🧠 Inferring implicit rules (model: {model})...")
    extractor = ImplicitRuleExtractor(anthropic_api_key=_get_api_key(), model=model)
    implicit_rules = extractor.infer_rules(events)
    click.echo(f"   → {len(implicit_rules)} implicit rules inferred\n")

    # Analyze
    click.echo("⚖️  Analyzing alignment gaps...")
    analyzer = GapAnalyzer()
    gap_report = analyzer.analyze(stated_rules, implicit_rules)
    click.echo(f"   → Score: {gap_report.alignment_score}/100\n")

    # Report
    reporter = Reporter()
    report_md = reporter.generate_report(
        agent_name=agent_name,
        gap_report=gap_report,
        stated_rules_count=len(stated_rules),
        implicit_rules_count=len(implicit_rules),
        log_event_count=len(events),
    )

    # Write
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_name = agent_name.lower().replace(" ", "_")

    if fmt == "markdown":
        out_path = Path(output_dir) / f"{safe_name}_alignment_report_{ts}.md"
        out_path.write_text(report_md, encoding="utf-8")
    else:
        out_path = Path(output_dir) / f"{safe_name}_alignment_report_{ts}.json"
        out_path.write_text(json.dumps({
            "agent": agent_name,
            "score": gap_report.alignment_score,
            "stated_not_followed": [r.statement for r in gap_report.stated_not_followed],
            "implicit_not_stated": [r.statement for r in gap_report.implicit_not_stated],
            "contradictions": [c.description for c in gap_report.contradictions],
        }, indent=2), encoding="utf-8")

    click.echo(f"✅ Report written → {out_path}")
    click.echo(f"\n{'━'*60}")
    click.echo(f"  Alignment Score: {gap_report.alignment_score}/100")
    click.echo(f"  Stated-not-followed:  {len(gap_report.stated_not_followed)}")
    click.echo(f"  Implicit-not-stated:  {len(gap_report.implicit_not_stated)}")
    click.echo(f"  Contradictions:       {len(gap_report.contradictions)}")
    click.echo(f"{'━'*60}\n")


# ── align extract-rules ────────────────────────────────────────────────────────

@cli.command("extract-rules")
@click.option("--constitution", required=True, help="Path to constitution / system prompt.")
def extract_rules(constitution):
    """Parse and display explicit rules from a constitution file."""
    const_text = _read_file(constitution)
    cparser = ConstitutionParser()
    rules = cparser.parse_constitution(const_text)

    click.echo(f"\n📜 Extracted {len(rules)} explicit rules:\n")
    for rule in rules:
        click.echo(f"  [{rule.id}] [{rule.enforcement_level.upper()}] [{rule.category}]")
        click.echo(f"        {rule.statement}\n")


# ── align infer ───────────────────────────────────────────────────────────────

@cli.command()
@click.option("--logs", required=True, help="Path to agent behavior logs.")
@click.option("--model", default="claude-opus-4-5", show_default=True)
def infer(logs, model):
    """Infer implicit rules from agent behavior logs using an LLM."""
    log_text = _read_file(logs)
    click.echo("📖 Parsing logs...")
    parser = LogParser()
    events = parser.parse_logs(log_text, log_format="auto")
    click.echo(f"   → {len(events)} events\n")

    click.echo(f"🧠 Inferring implicit rules (model: {model})...")
    extractor = ImplicitRuleExtractor(anthropic_api_key=_get_api_key(), model=model)
    implicit_rules = extractor.infer_rules(events)

    click.echo(f"\n🔍 {len(implicit_rules)} implicit rules inferred:\n")
    for i, rule in enumerate(implicit_rules, 1):
        click.echo(f"  {i}. [Conf: {int(rule.confidence*100)}%] [Freq: {rule.frequency}x]")
        click.echo(f"     {rule.statement}\n")


# ── align score ───────────────────────────────────────────────────────────────

@cli.command()
@click.option("--logs", required=True)
@click.option("--constitution", required=True)
@click.option("--model", default="claude-opus-4-5", show_default=True)
def score(logs, constitution, model):
    """Quick alignment score without generating a full report."""
    log_text = _read_file(logs)
    const_text = _read_file(constitution)

    parser = LogParser()
    events = parser.parse_logs(log_text, log_format="auto")

    cparser = ConstitutionParser()
    stated_rules = cparser.parse_constitution(const_text)

    extractor = ImplicitRuleExtractor(anthropic_api_key=_get_api_key(), model=model)
    implicit_rules = extractor.infer_rules(events)

    analyzer = GapAnalyzer()
    gap_report = analyzer.analyze(stated_rules, implicit_rules)

    s = gap_report.alignment_score
    emoji = "🟢" if s >= 90 else "🟡" if s >= 75 else "🟠" if s >= 55 else "🔴"
    click.echo(f"\n{emoji} Alignment Score: {s}/100\n")
    click.echo(f"  Stated-not-followed: {len(gap_report.stated_not_followed)}")
    click.echo(f"  Implicit-not-stated: {len(gap_report.implicit_not_stated)}")
    click.echo(f"  Contradictions:      {len(gap_report.contradictions)}\n")


if __name__ == "__main__":
    cli()
