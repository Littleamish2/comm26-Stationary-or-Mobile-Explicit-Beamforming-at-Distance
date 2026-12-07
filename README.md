# SoMEBaD: dual-RX (1 TX antenna, 2 RX antennas, receive beamforming with MRC)



Radios: a stock Pluto transmits; a 2R2T-modified Pluto receives on two antennas about half a wavelength
apart (~16 cm at 915 MHz). The radios can be on separate computers, and no link between them is needed.

    pip install -r requirements.txt
    python qpsk_tx.py                          # stock Pluto
    python qpsk_rx_beamformer.py [distance_m]  # modified Pluto: scores RX0 alone vs MRC-beamformed
    python summarize_results.py                # BER / SNR per distance, maximum range

Two Plutos on one computer: PLUTO_URI=usb:X.XX.5 python qpsk_rx_beamformer.py
libiio is needed to run this experiment

The file sdr_finder.py is a helper script to find the SDR device as a USB port utilizing Libiio.

The file qpsk_common.py formats the packet, performs pulse shaping and synchronization, demodulation, and BER and SNR estimation

The file qpsk_tx.py is the transmitter for receive beamforming

The file qpsk_rx_beamformer.py instantiates the two receiver 

The file beamforming.py does the MRC for receive beamforming
