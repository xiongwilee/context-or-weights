#!/bin/bash
# Engineering check of routing, wrong-adapter reruns, MoA and best-of-3 on development data. Pilot adapters stand in; the scores mean nothing.
set -e; cd "$(dirname "$0")/.."; P=".venv/bin/python -B"; T="--tasks data/dev/new_conflict.jsonl"; I="$P lab/infer.py"; M=lr-memory-3e-5-s900; F=lr-fixed-3e-5-s900; V=pilot4-varied-s900
$P lab/route.py smoke-dev --tasks data/dev/dev.jsonl; $P lab/route.py smoke-new $T
$I smoke-p1 --arm memory $T --domains shop --adapter $M --limit 8
$I smoke-p2 --arm memory $T --domains shop --adapter $F --limit 8
$I smoke-moa --arm memory $T --domains shop --adapter $V --proposals smoke-p1,smoke-p2 --limit 8
$I smoke-wrong --arm memory $T --route smoke-new --as shop --adapter $M
for k in 1 2 3; do $I smoke-try$k --arm memory $T --domains shop --adapter $M --temp 0.7 --sample_seed $k --limit 8; done
$P lab/pick.py smoke-best smoke-try1 smoke-try2 smoke-try3
