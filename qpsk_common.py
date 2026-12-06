"""QPSK link shared by the TX and RX scripts.
Packet (symbols): [CFO tone][guard][QPSK training][guard][Gray-QPSK message][guard]
FS = 2.4 MS/s, SPS = 8 -> 300 kS/s, RRC rolloff 0.2 -> ~360 kHz wide. The channel is treated as flat."""
import numpy as np
from scipy.signal import fftconvolve, upfirdn
from commpy.filters import rrcosfilter

FC = 915e6
FS = int(2.4e6)
SPS = 8
N1, N2, L = 512, 512, 7                       # tone length, training length, guard = L-1 zeros
TX_AMPLITUDE = 2**14 * 0.7
RX_BUFFER = 2**17
MESSAGE = "SoMEBaD: UVA ECE4710 beamforming test, message 0123456789".ljust(64)

BITS = np.unpackbits(np.frombuffer(MESSAGE.encode("ascii"), dtype=np.uint8))
PAYLOAD = (1 - 2.0 * BITS[0::2]) + 1j * (1 - 2.0 * BITS[1::2])         # Gray QPSK
PACKET_LEN = N1 + N2 + len(PAYLOAD) + 3 * (L - 1)
TRAIN_START = N1 + (L - 1)                    # packet start -> training
PAY_START = TRAIN_START + N2 + (L - 1)        # packet start -> payload

_, RRC = rrcosfilter(10 * SPS + 1, 0.2, SPS / FS, FS)
RRC = RRC / np.sqrt(np.sum(RRC**2))


# ---------------- transmit ----------------
def training(seed=42):
    rs = np.random.RandomState(seed)
    return np.sign(rs.randn(N2)) + 1j * np.sign(rs.randn(N2))


def packet(seed=42):
    tone = np.exp(1j * 2 * np.pi / N1 * np.arange(N1))
    guard = np.zeros(L - 1)
    return np.concatenate([tone, guard, training(seed), guard, PAYLOAD, guard])


def to_pluto(symbols):
    """Pulse-shape and scale symbols for the Pluto."""
    out = upfirdn(RRC, symbols, up=SPS)
    n = len(symbols) * SPS
    wave, tail = out[:n].copy(), out[n:]
    wave[:len(tail)] += tail                  # wrap the filter tail so the repeated buffer is periodic
    return (wave / np.max(np.abs(wave)) * TX_AMPLITUDE).astype(np.complex64)


# ---------------- receive ----------------
def to_symbols(x):
    """Matched filter, remove the CFO (4th power of QPSK is a tone at 4*CFO), pick the sampling phase."""
    y = fftconvolve(x, RRC, mode="same")
    spectrum = np.abs(np.fft.fft((y - np.mean(y))**4, 4 * len(y)))
    cfo = np.fft.fftfreq(4 * len(y), 1 / FS)[np.argmax(spectrum)] / 4
    y = y * np.exp(-2j * np.pi * cfo * np.arange(len(y)) / FS)
    tau = np.argmax([np.mean(np.abs(y[t::SPS])**2) for t in range(SPS)])
    return y[tau::SPS]


def find_packets(z, period=PACKET_LEN):
    """Packet starts: correlate with the training, fold by the period, take the peak."""
    corr = np.abs(np.correlate(z, training(), "valid"))
    n = len(corr) // period
    first = np.argmax(corr[:n * period].reshape(n, period).sum(axis=0))
    starts = first + period * np.arange(n) - TRAIN_START
    return starts[(starts >= 0) & (starts + period <= len(z))]


def gain(z, start, seed=42):
    """Complex channel gain from a packet's training symbols (least squares)."""
    t, ref = start + TRAIN_START, training(seed)
    return np.vdot(ref, z[t:t + N2]) / np.vdot(ref, ref)


def receive(x):
    """BER, SNR (from EVM) and the message from one RX stream. A failed sync counts as a dead link."""
    try:
        z = to_symbols(x)
        starts = find_packets(z)
        errors, sq_err = 0, 0.0
        for s in starts:
            eq = z[s + PAY_START:s + PAY_START + len(PAYLOAD)] / gain(z, s)   # equalize with the training gain
            bits = np.zeros(len(BITS), dtype=np.uint8)
            bits[0::2], bits[1::2] = eq.real < 0, eq.imag < 0                # Gray demap
            errors += np.sum(bits != BITS)
            sq_err += np.sum(np.abs(eq - PAYLOAD)**2)
        evm = np.sqrt(sq_err / (len(starts) * len(PAYLOAD) * 2))
        return dict(ber=errors / (len(starts) * len(BITS)), snr_db=-20 * np.log10(evm),
                    text=bytes(np.packbits(bits)).decode("ascii", "replace"))
    except Exception:
        return dict(ber=0.5, snr_db=np.nan, text="")


# ---------------- explicit beamforming (2 TX -> 1 RX) ----------------
PORT = 5005                 # RX -> TX feedback over UDP
PACKETS = 8                 # packets per cyclic TX buffer


def tx_sounding():
    """TX0 sends a pilot packet (seed 42), then TX1 sends one (seed 43); the other antenna is silent."""
    silence = np.zeros(PACKET_LEN)
    a = np.tile(np.concatenate([packet(42), silence]), PACKETS // 2)
    b = np.tile(np.concatenate([silence, packet(43)]), PACKETS // 2)
    return [to_pluto(a), to_pluto(b)]


def tx_data(v):
    """The same data packets from both antennas, scaled by the weights v (unit norm)."""
    wave = to_pluto(np.tile(packet(), PACKETS))
    return [v[0] * wave, v[1] * wave]


def estimate_h(x):
    """h = [h0, h1]: gains from TX0 and TX1 to the RX, from a sounding capture."""
    z = to_symbols(x)
    pairs = [np.array([gain(z, s, 42), gain(z, s + PACKET_LEN, 43)])
             for s in find_packets(z, 2 * PACKET_LEN)]
    if len(pairs) < 2:
        raise RuntimeError("sounding packets not found")
    pairs = [h * np.exp(-1j * np.angle(h[0])) for h in pairs]       # same phase reference
    return np.mean(pairs, axis=0)
