#!/usr/bin/env python3
"""
HORUS - sudden GPS spoofing attack PoC (self-contained).

Generates a normal PTP offset signal, injects one sudden jump, runs a simple
detector (rolling median + MAD), prints the detection latency and false
alarms, and draws the figure. No other file needed.

  python horus_sudden_poc.py
"""

import argparse
import csv
import random
import statistics
from datetime import datetime, timedelta, timezone

import matplotlib.pyplot as plt

TOWER_ID = "tower_01"
START_TIME = datetime(2026, 9, 14, 0, 0, 0, tzinfo=timezone.utc)


def build_signal(seed=42, duration_min=60, interval_s=5, normal_offset_ms=0.05,
                 noise_ms=0.01, jump_ms=50.0, attack_start_min=30.0,
                 attack_len_min=15.0, recovery_s=60, drift_ms=0.002):
    """One run: baseline + sudden jump + recovery."""
    rng = random.Random(seed)
    n = int(duration_min * 60 / interval_s)
    start = int(attack_start_min * 60 / interval_s)
    end = min(n, start + int(attack_len_min * 60 / interval_s))
    rec = int(recovery_s / interval_s)

    rows, drift = [], 0.0
    for i in range(n):
        ts = START_TIME + timedelta(seconds=i * interval_s)

        drift += rng.gauss(0, drift_ms)
        drift *= 0.995
        offset = normal_offset_ms + drift + rng.gauss(0, noise_ms)
        if rng.random() < 0.002:
            offset += rng.choice([-1, 1]) * rng.uniform(5, 20) * noise_ms

        jump = jump_ms * (1 + rng.uniform(-0.02, 0.02))
        attack_offset = 0.0
        if start <= i < end:
            attack_offset = jump
        elif rec and end <= i < end + rec:
            attack_offset = jump * (1 - (i - end + 1) / rec)

        rows.append({
            "tower_id": TOWER_ID,
            "timestamp": ts.isoformat(),
            "ptp_offset_ms": round(offset + attack_offset, 6),
            "is_attack_ground_truth": 1 if start <= i < end else 0,
        })
    return rows


def detect(offsets, window=12, k=6.0, floor=0.05, persist=3):
    """Rolling median/MAD detector; needs `persist` samples in a row."""
    alerts, streak, first = [], 0, None
    for i in range(len(offsets)):
        hist = offsets[max(0, i - window):i]
        if len(hist) < window // 2:
            continue
        med = statistics.median(hist)
        mad = statistics.median([abs(x - med) for x in hist]) * 1.4826
        if abs(offsets[i] - med) > max(k * mad, floor):
            streak += 1
            if streak >= persist:
                alerts.append(i)
                if first is None:
                    first = i
        else:
            streak = 0
    return first, alerts


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--jump-ms", type=float, default=50.0)
    p.add_argument("--attack-start", type=float, default=30.0)
    p.add_argument("--attack-length", type=float, default=15.0)
    p.add_argument("--duration", type=float, default=60.0)
    p.add_argument("--interval", type=float, default=5.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--csv", default="telemetry_sudden.csv")
    p.add_argument("--out", default="horus_poc_sudden.png")
    args = p.parse_args()

    rows = build_signal(seed=args.seed, duration_min=args.duration,
                        interval_s=args.interval, jump_ms=args.jump_ms,
                        attack_start_min=args.attack_start,
                        attack_len_min=args.attack_length)
    with open(args.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    offsets = [r["ptp_offset_ms"] for r in rows]
    truth = [r["is_attack_ground_truth"] for r in rows]
    times = [datetime.fromisoformat(r["timestamp"]) for r in rows]
    start_idx = truth.index(1)

    first, alerts = detect(offsets)
    false_alarms = sum(1 for a in alerts if a < start_idx)

    print(f"samples          : {len(offsets)}  (saved to {args.csv})")
    print(f"normal offset    : {statistics.mean(offsets[:start_idx]):.4f} ms")
    print(f"offset in attack : {statistics.mean(offsets[start_idx:start_idx + 60]):.3f} ms")
    if first is None:
        print("first detection  : none")
    else:
        print(f"first detection  : sample {first} "
              f"({(first - start_idx) * args.interval:.0f} s after the attack began)")
    print(f"false alarms     : {false_alarms}")

    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(times, offsets, lw=1.2, color="#1f3a5f", label="PTP offset")
    ax.axvline(times[start_idx], color="#c0392b", ls="--", lw=1.5, label="attack starts")
    if first is not None:
        ax.plot(times[first], offsets[first], "o", ms=8, color="#e67e22", label="detected")
        ax.annotate(f"detected after {(first - start_idx) * args.interval:.0f} s",
                    xy=(times[first], offsets[first]),
                    xytext=(25, 45 if offsets[first] < max(offsets) * 0.35 else -60),
                    textcoords="offset points",
                    arrowprops=dict(arrowstyle="->", color="#e67e22"), color="#e67e22")
    ax.set_ylim(top=max(offsets) * 1.18)
    ax.set_title("HORUS PoC - sudden GPS spoofing attack on tower time sync")
    ax.set_xlabel("time")
    ax.set_ylabel("PTP offset (ms)")
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(args.out, dpi=150)
    print(f"figure saved     : {args.out}")
    plt.show()


if __name__ == "__main__":
    main()
