# Context, Weights, or Both?

Code, data and per-task results for the paper **"Context, Weights, or Both? How Fine-Tuned Tool Agents Handle Unseen Business Rules"** ([PDF](paper/main.pdf), working draft).

**中文：** [通俗介绍](INTRODUCTION.zh.md) · [论文中文版 PDF](paper/main-zh.pdf)

Should an agent's business rules stay in the prompt or be trained into the weights? And should a trained model be split by domain? We compare the options with LoRA on Qwen3-8B/4B, on rules that never appear in training, with the manual available at test time.

| Qwen3-8B, 192 tasks on 48 unseen rule families | Tasks solved |
|---|---|
| Manual in the prompt, no training | 23.4% |
| Manual + 4 retrieved examples, no training | 32.3% |
| Trained to memorize the rules (8 seeds) | 39.6% |
| Trained with the manual in view (8 seeds) | 49.3% |
| Same, rules varied randomly in training (8 seeds) | 53.7% |

The last step (49.3 → 53.7) is not statistically confirmed, and neither is a benefit from splitting by domain when a manual is available. Splitting helped only when conflicting rules had to be recalled from memory; without conflict that gain disappeared. By domain, the evidence is stronger for education than for shopping (exploratory; see the paper). All tasks are synthetic and in Chinese.

## Status

- All planned training runs are finished. One of them (rank-48 mix without conflict, seed 1004) diverged; it is kept in all main figures, and the paper also shows results without it.
- The main model is on Hugging Face as [LoRA](https://huggingface.co/xiongwilee/context-or-weights-qwen3-8b-lora), [merged](https://huggingface.co/xiongwilee/context-or-weights-qwen3-8b-merged) and [MLX 4-bit](https://huggingface.co/xiongwilee/context-or-weights-qwen3-8b-mlx-4bit) weights.
- No human check of sampled tasks has been recorded yet.
- An AI assistant (Claude) helped design the study, wrote most of the code and tasks, ran the experiments and drafted the paper, under the author's direction.

## Layout

| Folder | Content |
|---|---|
| `bank/` | Rules, simulated tools, scorer, task generator, checks |
| `data/` | Training, development and test sets |
| `lab/` | Training, inference, statistics, job lists, model packaging |
| `analysis/` | One script per experiment |
| `plan/` | Plan frozen before testing (`PLAN.md`, `FROZEN.json`) and result notes, in Chinese |
| `results/` | Per-task outputs with full traces, router outputs, training configs and losses |
| `paper/` | LaTeX source; `make_numbers.py` computes every experimental number from the raw results |

The development and test sets are public here. Please do not train on `data/dev` or `data/test`.

`plan/PLAN.md` differs from the frozen original in one table cell, where a local folder path was removed. Its hash therefore does not match `FROZEN.json`, and the scripts skip that one file. The other 44 frozen files are unchanged.

## Reproduce the paper's numbers

No GPU is needed.

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.lock
tar -xJf results/runs.tar.xz
cd paper && ../.venv/bin/python -B make_numbers.py && tectonic main.tex && tectonic main-zh.tex
```

The PDF build uses the macOS fonts Songti SC and Heiti SC.

## Train and evaluate

This needs an Apple silicon Mac; the 8B runs peaked at about 31 GB of memory. `fetch_model.py REPO REVISION` downloads a pinned base model into `models/` and checks every file. Revisions used: Qwen3-8B `b968826d9c46dd6066d109eabc6255188de91218`, Qwen3-4B `1cfa9a7208912126459214e8b04321603b3df60c`, Qwen3-1.7B `70d244cc86ccca08cf5af4e1e306ecf908b1ad5e`.

```bash
.venv/bin/python -B lab/train.py my-run --arm fixed --n 100 --seed 1 --lr 1e-5
.venv/bin/python -B lab/infer.py my-run-new --arm fixed --tasks data/test/main.jsonl --conds new --adapter my-run
```

Programs written by the model are run in a macOS sandbox (`bank/runner.py`).

## License

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 xiongwilee.

## Contact

xiongwilee, xiongwilee@foxmail.com
