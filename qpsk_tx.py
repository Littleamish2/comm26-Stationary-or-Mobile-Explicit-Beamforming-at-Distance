"""One-antenna transmitter (stock Pluto). Run first; Ctrl+C to stop."""
import os
import time
import adi
import numpy as np

from sdr_finder import find_pluto
import qpsk_common as link

TX_GAIN = -10               # TX hardware gain (dB)
N_REPEATS = 32              # Number of repeated packets

# Two Plutos on one computer? PLUTO_URI=usb:2.29.5 python qpsk_tx.py

# To set up environment for ONE radio if Libiio is not installed,
# use
# Windows: "set PLUTO_URI=usb:" in command prompt & 'echo %PLUTO_URI%' to check
# Mac: 'export PLUTO_URI="usb:"' in terminal & 'echo $PLUTO_URI' to check

sdr = adi.Pluto(uri=os.environ.get("PLUTO_URI") or find_pluto())
sdr.sample_rate = link.FS
sdr.tx_lo = int(link.FC)
sdr.tx_rf_bandwidth = int(2e6)
sdr.tx_hardwaregain_chan0 = TX_GAIN
sdr.tx_cyclic_buffer = True

try:
    sdr.tx(link.to_pluto(np.tile(link.packet(), N_REPEATS)))
    print("Transmitting. Press Ctrl+C to stop.")
    while True:
        time.sleep(0.5)
except KeyboardInterrupt:
    pass
finally:
    sdr.tx_destroy_buffer()
