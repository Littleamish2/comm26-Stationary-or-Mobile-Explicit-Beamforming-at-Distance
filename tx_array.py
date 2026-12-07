#use with the two rdx antenna modified pluto, otherwise won't work
#start this tranmission on one terminal, it'll keep transmitting
#start the rx code on another terminal
import json
import os
import socket
import adi
import numpy as np

from sdr_finder import find_pluto
import qpsk_common as link

TX_GAIN = -10 # in dB

#sdr setup
sdr.sample_rate = link.FS
sdr.tx_lo = int(link.FC)
sdr.tx_rf_bandwidth = int(2e6)
sdr.tx_enabled_channels = [0, 1]
sdr.tx_hardwaregain_chan0 = TX_GAIN
sdr.tx_hardwaregain_chan1 = TX_GAIN
sdr.tx_cyclic_buffer = True

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", link.PORT))

try:
    sdr.tx(link.tx_sounding())
    print("Sounding. Waiting for feedback (Ctrl+C to stop).")
    last = None
    while True:
        msg = json.loads(sock.recvfrom(4096)[0])
        if msg == last: 
            continue
        last = msg
        if msg["cmd"] == "stop":
            break
        v = np.array(msg["v"][0::2]) + 1j * np.array(msg["v"][1::2])
        sdr.tx_destroy_buffer()
        sdr.tx(link.tx_sounding() if msg["cmd"] == "sound" else link.tx_data(v))
        print(msg["cmd"], np.abs(v).round(2))

except KeyboardInterrupt:
    pass
finally:
    sdr.tx_destroy_buffer()
