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


def log(trial, config, r):
    print(f"     {config:4s} BER={r['ber']:.4%}  SNR={r['snr_db']:5.1f} dB")
    new = not os.path.exists("results.csv")
    with open("results.csv", "a") as f:
        if new:
            f.write("trial,config,ber,snr_db\n")
        f.write(f"{trial},{config},{r['ber']},{r['snr_db']}\n")

trial = 0
sleepTime=5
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
        log(trial, "QPSK", receive(rx0))
        r = receive(apply_weights(rx0, rx1, mrc_weights(rx0, rx1)))
        log(trial, "W/ MRC", r)
        print(f"     message: {r['text']!r}")

        trial += 1





finally:
    del sdr
