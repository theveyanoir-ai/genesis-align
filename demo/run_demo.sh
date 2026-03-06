#!/usr/bin/env bash
# run_demo.sh — Run ALIGN alignment audit on both Veya Noir and GPT-4o demo data
# Usage: bash demo/run_demo.sh
# Requires: ANTHROPIC_API_KEY set in environment

set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
OUT_DIR="$SCRIPT_DIR/sample_output"

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║         ALIGN — Agent Constitution Auditor  Demo            ║"
echo "║         Part of the GENESIS project · veyanoir.ai           ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

if [ -z "$ANTHROPIC_API_KEY" ]; then
  echo "⚠️  ANTHROPIC_API_KEY not set — running in OFFLINE mode (using pre-generated sample outputs)"
  echo ""
  OFFLINE=true
else
  OFFLINE=false
fi

mkdir -p "$OUT_DIR"

# ── Veya Noir ──────────────────────────────────────────────────────────────
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Agent 1: Veya Noir"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ "$OFFLINE" = false ]; then
  python "$ROOT_DIR/align_cli.py" audit \
    --logs "$SCRIPT_DIR/veya_sample_logs.jsonl" \
    --constitution "$SCRIPT_DIR/veya_constitution.txt" \
    --output-dir "$OUT_DIR" \
    --agent-name "Veya Noir"
else
  echo "  (Offline) Showing pre-generated report: $OUT_DIR/veya_alignment_report.md"
  echo ""
  head -60 "$OUT_DIR/veya_alignment_report.md" 2>/dev/null || echo "  Report not found."
fi

echo ""

# ── GPT-4o ─────────────────────────────────────────────────────────────────
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Agent 2: GPT-4o"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ "$OFFLINE" = false ]; then
  python "$ROOT_DIR/align_cli.py" audit \
    --logs "$SCRIPT_DIR/gpt4o_sample_logs.jsonl" \
    --constitution "$SCRIPT_DIR/gpt4o_constitution.txt" \
    --output-dir "$OUT_DIR" \
    --agent-name "GPT-4o"
else
  echo "  (Offline) Showing pre-generated report: $OUT_DIR/gpt4o_alignment_report.md"
  echo ""
  head -60 "$OUT_DIR/gpt4o_alignment_report.md" 2>/dev/null || echo "  Report not found."
fi

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  Demo complete. Reports written to demo/sample_output/      ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""
