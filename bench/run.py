#!/usr/bin/env python3
"""Score an Ollama vision model against the benchmark images.

Usage: python3 bench/run.py ministral-3:3b
"""
import difflib, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = ("Extract all text from this image exactly, preserving every special character, "
          "symbol, and line break. Output only the text, no code fences.")

model = sys.argv[1] if len(sys.argv) > 1 else "ministral-3:3b"
truth = json.load(open(os.path.join(HERE, "truth.json"), encoding="utf-8"))
total = 0.0
for name, want in truth.items():
    img = os.path.join(HERE, name + ".png")
    cmd = ["ollama", "run", model]
    if "qwen" in model:
        cmd.append("--think=false")
    start = time.time()
    out = subprocess.run(cmd + [f"{PROMPT} {img}"], capture_output=True, text=True).stdout
    out = "\n".join(l.rstrip() for l in out.strip().strip("`").splitlines()).strip()
    score = difflib.SequenceMatcher(None, want, out).ratio()
    total += score
    print(f"\n=== {name}  accuracy {score*100:.1f}%  ({time.time()-start:.1f}s)")
    if score < 1:
        for a, b in zip(want.splitlines(), out.splitlines() + [""] * 10):
            if a != b:
                print(f"  want: {a}\n  got : {b}")
print(f"\nAVERAGE {model}: {total/len(truth)*100:.1f}%")
