"""Run a converted release model on the 192 unseen-rule tasks with the frozen inference code. python analysis/release_check.py merged|mlx-4bit"""
import sys;from pathlib import Path;R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'lab'))
import infer
k=sys.argv[1];infer.MODELS['8b']=R/f'release/hf-{k}'
sys.argv=['infer.py',f'release-{k}-new','--arm','fixed','--tasks','data/test/main.jsonl','--conds','new'];infer.main()
