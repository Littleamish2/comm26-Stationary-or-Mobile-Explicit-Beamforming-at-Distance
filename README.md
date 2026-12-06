# SoMEBaD: dual-TX (2 TX antennas, 1 RX antenna, explicit / closed-loop transmit beamforming)

Radios: a 2R2T-modified Pluto transmits on two antennas about half a wavelength apart (~16 cm at 915 MHz);
a stock Pluto receives and sends the weights back over UDP port 5005. Both computers must be on the same
network, and the TX computer must allow inbound UDP 5005.

    pip install -r requirements.txt
    python tx_array.py                           # modified Pluto, start first
    python explicit_rx.py <TX_IP> [distance_m]   # stock Pluto: sound -> h -> weights -> score 1TX vs TXbf
    python summarize_results.py                  # BER / SNR per distance, maximum range

Two Plutos on one computer: PLUTO_URI=usb:2.28.5 python explicit_rx.py 127.0.0.1
