#!/usr/bin/env python3
"""Forma 精度/性能对比 runner。

对给定命令前缀（原生二进制或 npx WASM）各跑 cyl/flange 两份脚本若干次，
解析 CLI 自报的 eval 耗时、面数 F、体积 vol、水密 WT，并用 measure.py
从导出 GLB 实测圆度指标。结果存 JSON 并打印对照行。

用法:
  run_bench.py --label before-wasm --cmd "npx -y forma-3d" --outdir results
  run_bench.py --label after-native --cmd "/path/to/forma" --outdir results
脚本经 stdin 喂入（上游 CLI 两种形态都支持 heredoc/stdin）。
"""
import argparse
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def run_eval(cmd, script_path, glb_path):
    with open(script_path, "rb") as f:
        script = f.read()
    t0 = time.perf_counter()
    p = subprocess.run(cmd + ["eval", "--strict", "--out", glb_path],
                       input=script, capture_output=True, timeout=300)
    wall = time.perf_counter() - t0
    out = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    if p.returncode != 0:
        raise RuntimeError(f"eval failed rc={p.returncode}: {out[:500]}")
    ms = float(re.search(r"\[([\d.]+)ms\]", out).group(1))
    faces = int(re.search(r"F=(\d+)", out).group(1))
    vol = float(re.search(r"vol=([\d.]+)", out).group(1))
    wt = re.search(r"WT=(\w+)", out).group(1)
    return {"ms": ms, "faces": faces, "vol": vol, "wt": wt, "wall_s": wall}


def measure(args):
    p = subprocess.run([sys.executable, os.path.join(HERE, "measure.py")] + args,
                       capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise RuntimeError(f"measure failed: {p.stderr[:300]}")
    return json.loads(p.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--cmd", required=True, help="命令前缀，如 'npx -y forma-3d' 或 '/path/forma'")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args()
    cmd = a.cmd.split()
    os.makedirs(a.outdir, exist_ok=True)
    res = {"label": a.label, "cmd": a.cmd}

    # --- cyl ---
    cyl_runs = []
    glb = os.path.join(a.outdir, f"cyl-{a.label}.glb")
    for _ in range(a.runs):
        cyl_runs.append(run_eval(cmd, os.path.join(HERE, "cyl.forma"), glb))
    cyl = {
        "ms_median": statistics.median(r["ms"] for r in cyl_runs),
        "faces": cyl_runs[0]["faces"],
        "vol": cyl_runs[0]["vol"],
        "wt": cyl_runs[0]["wt"],
        "vol_rel_err_vs_pi": abs(cyl_runs[0]["vol"] - math.pi) / math.pi,
    }
    cyl.update(measure(["cyl", glb, "1"]))
    res["cyl"] = cyl

    # --- flange ---
    fl_runs = []
    glb_f = os.path.join(a.outdir, f"flange-{a.label}.glb")
    for _ in range(a.runs):
        fl_runs.append(run_eval(cmd, os.path.join(HERE, "flange.forma"), glb_f))
    fl = {
        "ms_median": statistics.median(r["ms"] for r in fl_runs),
        "faces": fl_runs[0]["faces"],
        "vol": fl_runs[0]["vol"],
        "wt": fl_runs[0]["wt"],
    }
    fl["hole_center"] = measure(["hole", glb_f, "0", "0", "0.5"])
    res["flange"] = fl

    out_json = os.path.join(a.outdir, f"result-{a.label}.json")
    with open(out_json, "w") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    print(f"saved: {out_json}")


if __name__ == "__main__":
    main()
