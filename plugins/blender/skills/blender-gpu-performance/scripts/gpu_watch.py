#!/usr/bin/env python3
"""Run a command and report how busy the graphics card was (NVIDIA, needs nvidia-smi).

python gpu_watch.py [--every SECONDS] -- COMMAND [ARGUMENT ...]
Prints one GPU line at the end and returns the exit code of the command.
"""
import argparse
import shutil
import subprocess
import sys
import threading
import time

QUERY = ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,power.draw", "--format=csv,noheader,nounits"]


def number(text):
    try:
        return float(text)
    except ValueError:  # some cards answer [N/A]
        return 0.0


def sample(rows, stop, every):
    while not stop.is_set():
        out = subprocess.run(QUERY, capture_output=True, text=True, check=False).stdout.strip()
        if out:
            rows.append([number(v) for v in out.splitlines()[0].split(",")])
        stop.wait(every)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--every", type=float, default=0.5, help="seconds between two readings")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("no command given")
    if not shutil.which("nvidia-smi"):
        parser.error("nvidia-smi not found: this script reads NVIDIA cards only")
    rows, stop = [], threading.Event()
    watcher = threading.Thread(target=sample, args=(rows, stop, args.every), daemon=True)
    start = time.time()
    watcher.start()
    try:
        code = subprocess.run(command, check=False).returncode
    finally:
        stop.set()
        watcher.join()
    use = [r[0] for r in rows] or [0.0]
    busy = 100 * sum(u > 80 for u in use) / len(use)
    idle = 100 * sum(u < 10 for u in use) / len(use)
    memory = max((r[1] for r in rows), default=0)
    total = rows[0][2] if rows else 0
    power = sum(r[3] for r in rows) / max(len(rows), 1)
    print(f"GPU {time.time() - start:.1f} s, average {sum(use) / len(use):.0f} %, busy {busy:.0f} % and idle {idle:.0f} % of the time, "
          f"memory up to {memory:.0f} of {total:.0f} MiB, {power:.0f} W")
    return code


if __name__ == "__main__":
    sys.exit(main())
