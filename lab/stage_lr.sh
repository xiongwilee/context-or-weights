#!/bin/bash
# Learning-rate stage, development data only. Resumable: finished runs are skipped. It never freezes and never starts experiment 1.
set -e; cd "$(dirname "$0")/.."; P=".venv/bin/python -B"; N="--tasks data/dev/new.jsonl --base 4b"
$P lab/jobs.py lr --go
$P lab/lr_select.py
# Can 4B do unseen rules at all? One pilot training, so experiment 3 is not planned on a model that scores zero.
test -f models/Qwen3-4B/SOURCE.json
$P lab/infer.py pilot4-manual4b-new --arm manual $N
$P lab/train.py pilot4-4b-fixed-s900 --arm fixed --n 100 --seed 900 --lr 3e-5 --base 4b
$P lab/infer.py pilot4-4b-fixed-s900-new --arm fixed $N --adapter pilot4-4b-fixed-s900
$P lab/summary.py pilot4-manual4b-new pilot4-4b-fixed-s900-new
