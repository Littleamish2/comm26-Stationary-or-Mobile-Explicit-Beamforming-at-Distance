import matplotlib.pyplot as plt
import numpy as np
import adi

from scipy.signal import upfirdn
from commpy.filters import rrcosfilter

from sdr_finder import find_pluto


from scipy.signal import upfirdn
from commpy.filters import rrcosfilter


# ============================================================
# I/O SETUP
# ============================================================

PLUTO_URI = find_pluto()

print("Found Pluto:", PLUTO_URI)

sdr = adi.Pluto(uri=PLUTO_URI)


# ============================================================
# USER CONFIGURATION
# ============================================================

FC = 915e6                  # RF carrier frequency (Hz)
FS = int(1e6)               # Baseband sample rate (Hz)
TX_GAIN = -10               # TX hardware gain (dB)

SPS = 8                     # Samples per symbol
DECIMATION = 2              # Intended RX decimation
REMSPS = SPS // DECIMATION

N1 = 512                    # CFO training sequence length
N2 = 512                    # QPSK training sequence length
L = 7                       # Maximum channel impulse response (symbols)
N_REPEATS = 32              # Number of repeated packets

ROLLOFF = 0.2               # RRC rolloff factor
FILTER_SPAN = 10            # Filter span in symbols

CFO_HZ = 1000               # Artificial CFO (Hz)

MULTIPATH_DELAY = 2*SPS + 2 # Multipath delay (samples)
MULTIPATH_GAIN = 0.75       # Multipath amplitude

TX_AMPLITUDE = 2**14 * 0.7

np.random.seed(42)


# ============================================================
# GENERATE QPSK TRAINING PACKET
# ============================================================

# CFO estimation training sequence
cfo_training = np.exp(
    1j * (2*np.pi/N1) * np.arange(N1)
)

# Guard interval
guard1 = np.zeros(L-1, dtype=complex)

# Random QPSK training sequence
qpsk_training = (
    np.sign(np.random.randn(N2))
    + 1j*np.sign(np.random.randn(N2))
)

# Guard interval
guard2 = np.zeros(L-1, dtype=complex)

# Construct one packet
packet = np.concatenate([
    cfo_training,
    guard1,
    qpsk_training,
    guard2
])

# Repeat packet
tx_symbols = np.tile(packet, N_REPEATS)

print("Number of transmitted symbols:", len(tx_symbols))


# ============================================================
# RRC TRANSMIT FILTER (COMMPY)
# ============================================================

Ts = SPS / FS

N_TAPS = FILTER_SPAN * SPS + 1

t, rrc_taps = rrcosfilter(
    N_TAPS,
    ROLLOFF,
    Ts,
    FS
)

# Normalize filter energy
rrc_taps /= np.sqrt(np.sum(rrc_taps**2))

# Upsample and pulse shape
tx_data = upfirdn(
    rrc_taps,
    tx_symbols,
    up=SPS
)

print("RRC filter taps:", len(rrc_taps))
print("Pulse-shaped signal length:", len(tx_data))


# ============================================================
# ARTIFICIAL MULTIPATH
# ============================================================

# Delayed copy of transmitted signal
delayed_signal = np.zeros_like(tx_data)

delayed_signal[MULTIPATH_DELAY:] = (
    tx_data[:-MULTIPATH_DELAY]
)

# Combine direct and delayed paths
tx_data = tx_data - MULTIPATH_GAIN * delayed_signal


# ============================================================
# ARTIFICIAL CARRIER FREQUENCY OFFSET
# ============================================================

n = np.arange(len(tx_data))

cfo = np.exp(
    1j * 2*np.pi*CFO_HZ*n/FS
)

tx_data *= cfo


# ============================================================
# NORMALIZE AND SCALE FOR PLUTO
# ============================================================

tx_data /= np.max(np.abs(tx_data))

tx_data *= TX_AMPLITUDE

tx_data = tx_data.astype(np.complex64)


# ============================================================
# CONNECT TO PLUTO SDR
# ============================================================

sdr.sample_rate = FS

sdr.tx_lo = int(FC)
sdr.tx_hardwaregain_chan0 = TX_GAIN


# ============================================================
# OPTIONAL: PLOT TRANSMITTED SIGNAL
# ============================================================

plt.figure(figsize=(12, 5))

plt.plot(np.real(tx_data[:500]), label="I")
plt.plot(np.imag(tx_data[:500]), label="Q")

plt.title("Transmitted QPSK Waveform")
plt.xlabel("Sample")
plt.ylabel("Amplitude")
plt.legend()
plt.grid()

plt.show()


# ============================================================
# START CYCLIC TRANSMISSION
# ============================================================

sdr.tx_cyclic_buffer = True

try:

    sdr.tx(tx_data)

    print("\nPluto transmitting QPSK training packets.")
    print(f"RF frequency: {FC/1e6:.3f} MHz")
    print(f"Sample rate: {FS/1e6:.3f} MHz")
    print(f"Artificial CFO: {CFO_HZ} Hz")
    print(f"Samples per symbol: {SPS}")
    print("\nPress Ctrl+C to stop transmission.")

    # Keep script running until interrupted
    while True:
        pass

except KeyboardInterrupt:

    print("\nCtrl+C detected. Stopping transmission...")

finally:

    # Stop cyclic transmission and release buffer
    sdr.tx_destroy_buffer()

    print("Transmission stopped. TX buffer released.")
