#!/bin/bash
# New-bank pilot, part 1: untrained models on development data only.
set -e; cd "$(dirname "$0")/.."; I=".venv/bin/python -B lab/infer.py"
$I pilot4-manual-new --arm manual --tasks data/dev/new.jsonl
$I pilot4-manual17-new --arm manual --tasks data/dev/new.jsonl --base 1.7b
$I pilot4-manual-dev --arm manual --tasks data/dev/dev.jsonl --conds same,changed
$I pilot4-both-new --arm both --tasks data/dev/new.jsonl
.venv/bin/python -B lab/summary.py pilot4-manual-new pilot4-manual17-new pilot4-manual-dev pilot4-both-new
