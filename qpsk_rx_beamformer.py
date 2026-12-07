"""Two-antenna receiver (modified Pluto). Scores RX0 alone vs the MRC-beamformed stream.
Usage: python qpsk_rx_beamformer.py [distance_m]"""
import os
import sys
import time

import adi

from sdr_finder import find_pluto
from qpsk_common import receive, FS, FC, RX_BUFFER
from beamforming import mrc_weights, apply_weights

DISTANCE_M = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
N_TRIALS = 6                # Number of buffers to receive and score
RX_GAIN = 30                # dB

TRIAL_NUMBER = 4  # Set experiment identifier here


# Two RX channels need adi.ad9361 (adi.Pluto only exposes one)
# Two Plutos on one computer? PLUTO_URI=usb:2.28.5 python qpsk_rx_beamformer.py
sdr = adi.ad9361(uri=os.environ.get("PLUTO_URI") or find_pluto())
sdr.sample_rate = FS
sdr.rx_lo = int(FC)
sdr.rx_rf_bandwidth = int(FS)
sdr.rx_enabled_channels = [0, 1]
sdr.rx_buffer_size = RX_BUFFER
sdr.gain_control_mode_chan0 = "manual"
sdr.rx_hardwaregain_chan0 = RX_GAIN
sdr.gain_control_mode_chan1 = "manual"
sdr.rx_hardwaregain_chan1 = RX_GAIN


def log(trial, config, r, message=""):
    print(f"     {config:4s} BER={r['ber']:.4%}  SNR={r['snr_db']:5.1f} dB")

    import csv

    new = not os.path.exists("results.csv")
    with open("results.csv", "a", newline="") as f:
        writer = csv.writer(f)

        if new:
            writer.writerow([
                "trial", "config", "ber", "snr_db",
                "message", "center_frequency_MHz",
                "sample_rate_MSamples", "experiment_number"
            ])

        writer.writerow([
            trial, config, r['ber'], r['snr_db'],
            message, FC / 1e6, FS / 1e6, TRIAL_NUMBER
        ])

trial = 0
sleepTime=6

try:
    while(trial < N_TRIALS):
        print(f"Waiting for [{trial}]")
        for i in range(sleepTime):
            print(f"{sleepTime - i} seconds remaining ")
            time.sleep(1)

        print(f"Starting [{trial}]")

        for _ in range(3):              # discard stale buffers
            sdr.rx()
        rx0, rx1 = sdr.rx()

        print(f"[{trial}]")

        # RX0 alone
        r0 = receive(rx0)
        log(trial, "QPSK", r0, r0['text'])

        # MRC beamforming
        r_mrc = receive(
            apply_weights(rx0, rx1, mrc_weights(rx0, rx1))
        )
        log(trial, "W/ MRC", r_mrc, r_mrc['text'])

        print(f"     QPSK message: {r0['text']!r}")
        print(f"     MRC message:  {r_mrc['text']!r}")

        trial += 1





finally:
    del sdr
