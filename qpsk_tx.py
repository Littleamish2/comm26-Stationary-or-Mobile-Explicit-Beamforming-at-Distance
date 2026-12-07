#need libiio for this code to run, this is the transmitter code

import os
import time
import adi
import numpy as np
from sdr_finder import find_pluto
import qpsk_common as link

TX_GAIN = -10
N_REPEATS = 32 

sdr = adi.Pluto(uri=os.environ.get("PLUTO_URI") or find_pluto())
sdr.sample_rate = link.FS
sdr.tx_lo = int(link.FC)
sdr.tx_rf_bandwidth = int(link.FS)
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
