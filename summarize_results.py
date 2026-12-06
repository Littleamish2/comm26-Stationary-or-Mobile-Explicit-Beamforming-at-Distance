"""Summarize explicit_results.csv. Usage: python summarize_results.py [csv] [ber_limit]
Prints mean BER / SNR per distance and link, and the largest distance with BER < limit."""
import csv
import sys
from collections import defaultdict
import numpy as np

FILE = sys.argv[1] if len(sys.argv) > 1 else "results.csv"
LIMIT = float(sys.argv[2]) if len(sys.argv) > 2 else 1e-2

data = defaultdict(list)                              # (distance, config) -> [(ber, snr)]
for row in csv.DictReader(open(FILE)):
    data[(float(row["distance_m"]), row["config"])].append((float(row["ber"]), float(row["snr_db"])))

reach = defaultdict(float)
for (dist, cfg), rows in sorted(data.items()):
    ber, snr = np.mean(rows, axis=0)
    print(f"{dist:6.0f} m  {cfg:10s}  trials={len(rows):2d}  BER={ber:.2e}  SNR={snr:5.1f} dB")
    if ber < LIMIT:
        reach[cfg] = max(reach[cfg], dist)

print(f"\nMax distance with mean BER < {LIMIT:g}:", dict(reach))
