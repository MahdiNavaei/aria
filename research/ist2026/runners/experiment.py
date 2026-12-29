import argparse
from research.ist2026.core import run
if __name__ == "__main__":
 p=argparse.ArgumentParser(); p.add_argument('--model',default='qwen2.5-coder:3b'); p.add_argument('--repeats',type=int,default=1); a=p.parse_args(); print(run(a.model,a.repeats))
