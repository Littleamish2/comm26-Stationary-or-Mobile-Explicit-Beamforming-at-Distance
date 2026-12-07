import csv
import os
import sys
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

FILE = sys.argv[1] if len(sys.argv) > 1 else "finalResults.csv"
OUT = sys.argv[2] if len(sys.argv) > 2 else "plots"
CONFIGS = [("QPSK", "QPSK", "tab:blue"), ("W/ MRC", "Beamforming (MRC)", "tab:orange")]
METRICS = [("snr_db", "SNR (dB)"), ("ber", "BER (%)")]
WIDTH = 0.38
# Fixed y-axis ticks and limits per metric so every subplot shares the same scale
Y_AXIS = {
    "snr_db": dict(ticks=[-20, -10, 0, 10, 20], lim=(-40, 25)),
    "ber": dict(ticks=np.arange(0, 0.71, 0.1), lim=(0, 0.75)),
}

# (freq, experiment) -> config -> trial -> {metric: value}
runs = defaultdict(lambda: defaultdict(dict))
with open(FILE, newline="", encoding="utf-8", errors="replace") as f:
    for row in csv.DictReader(f):
        key = (float(row["center_frequency_MHz"]), int(row["experiment_number"]))
        runs[key][row["config"]][int(row["trial"])] = {m: float(row[m]) for m, _ in METRICS}


def freq_label(mhz, sep=" "):
    """Format a frequency in MHz, switching to GHz at or above 1 GHz."""
    return f"{mhz / 1000:g}{sep}GHz" if mhz >= 1000 else f"{mhz:g}{sep}MHz"


def grouped_bars(ax, trials, metric, values, errors=None):
    """One QPSK bar and one beamforming bar per trial."""
    x = np.arange(len(trials))
    for i, (cfg, label, color) in enumerate(CONFIGS):
        offset = (i - 0.5) * WIDTH
        ax.bar(x + offset, values[cfg], WIDTH, label=label, color=color,
               yerr=None if errors is None else errors[cfg], capsize=3)
    ax.set_xticks(x, [str(t) for t in trials])
    ax.set_xlabel("Trial")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.grid(axis="y", alpha=0.3)
    ax.set_yticks(Y_AXIS[metric]["ticks"])
    ax.set_ylim(*Y_AXIS[metric]["lim"])
    if metric == "ber":                                 # stored as a fraction, shown as %
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))


os.makedirs(OUT, exist_ok=True)

# Per-frequency figures (wide, for slides): top row = SNR, bottom row = BER,
# one column per experiment run
for freq in sorted({k[0] for k in runs}):
    exps = sorted(e for fr, e in runs if fr == freq)
    fig, axes = plt.subplots(len(METRICS), len(exps), figsize=(4 * len(exps), 6.5),
                             squeeze=False, sharey="row", layout="constrained")
    for c, exp in enumerate(exps):
        run = runs[(freq, exp)]
        trials = sorted(run[CONFIGS[0][0]])
        for r, (metric, ylabel) in enumerate(METRICS):
            ax = axes[r, c]
            vals = {cfg: [run[cfg][t][metric] for t in trials] for cfg, _, _ in CONFIGS}
            grouped_bars(ax, trials, metric, vals)
            ax.set_title(f"Experiment {exp} - {ylabel}")
            if c == 0:
                ax.set_ylabel(ylabel)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncols=2)
    fig.suptitle(f"QPSK vs Beamforming @ {freq_label(freq)}", fontsize=14)
    path = os.path.join(OUT, f"snr_ber_{freq_label(freq, '')}.png")
    fig.savefig(path, dpi=150)
    print("Saved", path)

# Summary figure: mean +/- std across runs, per frequency
freqs = sorted({k[0] for k in runs})
fig, axes = plt.subplots(len(freqs), 2, figsize=(12, 3.6 * len(freqs)), squeeze=False,
                         layout="constrained")
for r, freq in enumerate(freqs):
    keys = [k for k in runs if k[0] == freq]
    trials = sorted(runs[keys[0]][CONFIGS[0][0]])
    for c, (metric, ylabel) in enumerate(METRICS):
        means, stds = {}, {}
        for cfg, _, _ in CONFIGS:
            data = np.array([[runs[k][cfg][t][metric] for t in trials] for k in keys])
            means[cfg], stds[cfg] = data.mean(axis=0), data.std(axis=0)
        ax = axes[r, c]
        grouped_bars(ax, trials, metric, means, stds)
        ax.set_ylabel(f"Mean {ylabel}")
        ax.set_title(f"{freq_label(freq)} - {ylabel} (n={len(keys)} runs)")
fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncols=2)
fig.suptitle("QPSK vs Beamforming - mean across experiments", fontsize=14)
path = os.path.join(OUT, "snr_ber_summary.png")
fig.savefig(path, dpi=150)
print("Saved", path)

plt.show()
