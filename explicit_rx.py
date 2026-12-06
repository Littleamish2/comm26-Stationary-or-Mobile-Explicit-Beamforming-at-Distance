"""One-antenna receiver (stock Pluto). Run tx_array.py on the 2-TX radio first.
Each trial: sound the channel -> h -> weights v = conj(h)/|h| -> feed v back -> score 1TX vs TXbf.
Both use the same total TX power.  Usage: python explicit_rx.py <TX_IP> [distance_m]"""
import json
import os
import socket
import sys
import time
import adi
import numpy as np

from sdr_finder import find_pluto
from qpsk_common import receive, estimate_h, FS, FC, RX_BUFFER, PORT

TX_IP = sys.argv[1]
DISTANCE_M = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
N_TRIALS = 10
RX_GAIN = 40                # dB

# Two Plutos on one computer? PLUTO_URI=usb:2.28.5 python explicit_rx.py 127.0.0.1
sdr = adi.Pluto(uri=os.environ.get("PLUTO_URI") or find_pluto())
sdr.sample_rate = FS
sdr.rx_lo = int(FC)
sdr.rx_rf_bandwidth = int(2e6)
sdr.rx_buffer_size = RX_BUFFER
sdr.gain_control_mode_chan0 = "manual"
sdr.rx_hardwaregain_chan0 = RX_GAIN

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def set_tx(cmd, v=(1, 0)):
    msg = json.dumps({"cmd": cmd, "v": [v[0].real, v[0].imag, v[1].real, v[1].imag]}).encode()
    for _ in range(3):                  # UDP can drop packets
        sock.sendto(msg, (TX_IP, PORT))
    time.sleep(1.0)                     # let the TX switch buffers


def capture():
    for _ in range(3):                  # discard stale buffers
        sdr.rx()
    return sdr.rx()


def log(trial, config, r):
    print(f"     {config:4s} BER={r['ber']:.2e}  SNR={r['snr_db']:5.1f} dB")
    new = not os.path.exists("results.csv")
    with open("results.csv", "a") as f:
        if new:
            f.write("trial,config,distance_m,ber,snr_db\n")
        f.write(f"{trial},{config},{DISTANCE_M},{r['ber']},{r['snr_db']}\n")


try:
    for trial in range(N_TRIALS):
        set_tx("sound")                                   # 1. measure h
        try:
            h = estimate_h(capture())
        except RuntimeError as err:
            print(f"[{trial}] {err}")
            continue
        v = np.conj(h) / np.linalg.norm(h)                # 2. weights: both paths add in phase at the RX
        print(f"[{trial}] |h|={np.abs(h).round(1)}  |v|={np.abs(v).round(2)}")

        set_tx("data", np.array([1, 0], dtype=complex))   # 3. baseline: TX0 only
        log(trial, "1TX", receive(capture()))

        set_tx("data", v)                                 # 4. beamformed
        r = receive(capture())
        log(trial, "TXbf", r)
        print(f"     message: {r['text']!r}")

finally:
    set_tx("stop")
