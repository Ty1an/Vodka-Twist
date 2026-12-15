"""Summarize clean in-world DLSS/DLAA windows from a Series X sweep log."""

import argparse
from datetime import datetime
from math import ceil
from pathlib import Path
import re
from statistics import median


PRESENTS = re.compile(
    r"times between presents over (\d+) frames: .*?95th percentile ([\d.]+), "
    r"99th ([\d.]+), .*total interval (\d+) us"
    r"(?:, over 30 FPS budget (\d+), over 45 FPS budget (\d+))?"
)
WORK = re.compile(
    r"(\d+) draws/frame; dropped per frame: 0 without a host pipeline "
    r"\(0 being made\), 0 indirect executions\b"
)
CHANGE = re.compile(r"change from one to the next: median ([\d.]+) ms, 95th percentile ([\d.]+)")


def gameplay(lines):
    ready = False
    unlocked = None
    for line in lines:
        if "DLSS: first frame evaluated" in line:
            ready = True
            unlocked = None
            yield None, None
        if not ready:
            continue
        if "camera-look lock state changed locked=" in line:
            unlocked = datetime.fromisoformat(line[:26]) if "locked=false" in line else None
            yield None, None
        elif unlocked is not None:
            yield unlocked, line


def windows(lines, min_draws=3000, max_draws=None):
    pending = None
    for unlocked, line in gameplay(lines):
        if not line:
            pending = None
            continue
        if "times between presents over" in line:
            pending = PRESENTS.search(line)
        elif pending and " fps, " in line:
            frames, p95, p99, us, slow30, slow45 = pending.groups()
            change = CHANGE.search(pending.string)
            pending = None
            work = WORK.search(line)
            if not work or not int(us) or not int(frames):
                continue
            draws = int(work[1])
            if draws < min_draws or (max_draws is not None and draws > max_draws):
                continue
            if (datetime.fromisoformat(line[:26]) - unlocked).total_seconds() > 5.05:
                delta = tuple(map(float, change.groups())) if change else None
                yield int(frames), int(us), draws, float(p95), float(p99), slow30, slow45, delta


TIMING = re.compile(r"Reflex (warp )?timing frame=(\d+) (?:marker=(\d+) )?ns=(\d+)(?: age_ms=([\d.]+))?")


def generation_summary(lines):
    """Report observations separately from the requested generation multiplier."""
    counts = {}
    for unlocked, line in gameplay(lines):
        if not line or "DLSS frame generation: running" not in line:
            continue
        if (datetime.fromisoformat(line[:26]) - unlocked).total_seconds() <= 5.05:
            continue
        match = re.search(r"status=0x0 presented_each=(\d+)", line)
        if match:
            n = int(match[1])
            counts[n] = counts.get(n, 0) + 1
    if counts:
        return "Streamline samples, " + ", ".join(f"{n}x in {counts[n]}" for n in sorted(counts))


def latency(lines):
    """CPU intervals after camera unlock, independent of the draw-count filter."""
    pending = {}
    for unlocked, line in gameplay(lines):
        if not line:
            pending.clear()
            continue
        if "timing frame=" not in line or not (match := TIMING.search(line)):
            continue
        warp, frame, marker, ns, age = match.groups()
        ns = int(ns)
        if marker == "0":
            if (datetime.fromisoformat(line[:26]) - unlocked).total_seconds() > 5.05:
                if len(pending) >= 64:
                    pending.pop(next(iter(pending)))
                pending[frame] = {"tick": ns}
        elif frame in pending:
            row = pending[frame]
            if marker == "2":
                row["submit"] = ns
            elif warp and age:
                row["warp"] = ns
                row["age"] = float(age)
            elif marker == "5":
                pending.pop(frame)
                if row["tick"] <= row.get("submit", -1) <= ns:
                    yield "tick to Present return", (ns - row["tick"]) / 1e6
                    yield "submit to Present return", (ns - row["submit"]) / 1e6
                    if row["submit"] <= row.get("warp", -1) <= ns:
                        elapsed = (ns - row["warp"]) / 1e6
                        yield "warp start to Present return", elapsed
                        yield "reference input age at warp", row["age"]
                        if 0 < row["age"] < 100:
                            yield "reference input age at Present return", row["age"] + elapsed


def latency_summary(lines):
    samples = {}
    for name, ms in latency(lines):
        samples.setdefault(name, []).append(ms)
    for name, times in samples.items():
        times.sort()
        p95 = times[ceil(0.95 * len(times)) - 1]
        yield f"{name} ({len(times)} samples): median {median(times):.2f} ms, p95 {p95:.2f} ms"


def summarize(rows):
    if not rows:
        return "no qualifying gameplay windows"
    frames, us, draws, p95, p99, slow30, slow45, deltas = zip(*rows)
    total = sum(frames)
    tails = ""
    if None not in slow30:
        for fps, counts in [(30, slow30), (45, slow45)]:
            late = sum(map(int, counts))
            tails += f", {late}/{total} ({late / total:.2%}) slower than {fps} FPS"
    if None not in deltas:
        typical, high = zip(*deltas)
        tails += f", frame-to-frame change (window medians) {median(typical):.2f} ms, p95 {median(high):.2f} ms"
    return (
        f"{len(rows)} windows, {total} frames, {median(draws):g} median draws, "
        f"{total * 1e6 / sum(us):.2f} rendered FPS, "
        f"median window p95 {median(p95):.2f} ms, p99 {median(p99):.2f} ms, "
        f"{sum(t <= 1000 / 45 for t in p95)}/{len(rows)} windows within 45 FPS at p95{tails}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs="+")
    parser.add_argument("--min-draws", type=int, default=3000)
    parser.add_argument("--max-draws", type=int)
    args = parser.parse_args()
    for path in args.logs:
        with path.open(encoding="utf-8-sig", errors="replace") as stream:
            print(path.name, summarize(list(windows(stream, args.min_draws, args.max_draws))))
            stream.seek(0)
            if observations := generation_summary(stream):
                print(" ", observations)
            stream.seek(0)
            for result in latency_summary(stream):
                print("  CPU timing only,", result)
