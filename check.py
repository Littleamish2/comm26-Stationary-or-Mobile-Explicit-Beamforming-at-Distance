# Quick offline sanity check (run in Python)
import numpy as np
import qpsk_common as qc
from beamforming import mrc_weights, apply_weights

tx = qc.to_pluto(np.tile(qc.packet(), 32))
# Simulate CFO = 12.3 kHz, fractional delay, 2-antenna channel, and noise
n = np.arange(len(tx))
rx_base = np.roll(tx, 17) * np.exp(2j * np.pi * 12300 * n / qc.FS)
rx0 = (0.8 + 0.3j) * rx_base + 50 * (np.random.randn(len(tx)) + 1j * np.random.randn(len(tx)))
rx1 = (-0.4 + 0.9j) * rx_base + 50 * (np.random.randn(len(tx)) + 1j * np.random.randn(len(tx)))

print("RX0:", qc.receive(rx0[:qc.RX_BUFFER]))
w = mrc_weights(rx0[:qc.RX_BUFFER], rx1[:qc.RX_BUFFER])
print("MRC:", qc.receive(apply_weights(rx0[:qc.RX_BUFFER], rx1[:qc.RX_BUFFER], w)))