#!/bin/bash
# New-bank pilot, part 2: one seed per training style, development data only. Run names match the learning-rate stage, so nothing is trained twice.
set -e; cd "$(dirname "$0")/.."; P=".venv/bin/python -B"
go(){ n=$1; arm=$2; shift 2
  $P lab/train.py $n --arm $arm --n 100 --seed 900 --lr 3e-5 "$@"
  b=(); [[ " $* " == *" 1.7b "* ]] && b=(--base 1.7b)
  $P lab/infer.py $n-new --arm $arm --tasks data/dev/new.jsonl --adapter $n ${b[@]+"${b[@]}"}
  $P lab/infer.py $n-dev --arm $arm --tasks data/dev/dev.jsonl --adapter $n ${b[@]+"${b[@]}"}
  $P lab/summary.py $n-new $n-dev; }
go lr-full17-3e-5-s900 fixed --base 1.7b --full
go lr-fixed-3e-5-s900 fixed
go lr-memory-3e-5-s900 memory
go pilot4-varied-s900 varied
