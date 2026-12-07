#QPSK link shared by the TX and RX scripts.
#Packet (symbols): [CFO tone][guard][QPSK training][guard][Gray-QPSK message][guard]
import numpy as np
from scipy.signal import fftconvolve, upfirdn
from commpy.filters import rrcosfilter

FC = 2e9
FS = int(30e6)
SPS = 8
N1, N2, L = 512, 512, 7    
TX_AMPLITUDE = 2**14 * 0.7
RX_BUFFER = 2**17
MESSAGE = "SoMEBaD: UVA ECE4710 beamforming test, message 0123456789".ljust(64)

BITS = np.unpackbits(np.frombuffer(MESSAGE.encode("ascii"), dtype=np.uint8))
PAYLOAD = (1 - 2.0 * BITS[0::2]) + 1j * (1 - 2.0 * BITS[1::2])
PACKET_LEN = N1 + N2 + len(PAYLOAD) + 3 * (L - 1)
TRAIN_START = N1 + (L - 1)         
PAY_START = TRAIN_START + N2 + (L - 1)  

_, RRC = rrcosfilter(10 * SPS + 1, 0.2, SPS / FS, FS)
RRC = RRC / np.sqrt(np.sum(RRC**2))


# transmit
def training(seed=42):
    rs = np.random.RandomState(seed)
    return np.sign(rs.randn(N2)) + 1j * np.sign(rs.randn(N2))


def packet(seed=42):
    tone = np.exp(1j * 2 * np.pi / N1 * np.arange(N1))
    guard = np.zeros(L - 1)
    return np.concatenate([tone, guard, training(seed), guard, PAYLOAD, guard])


def to_pluto(symbols):
    #pulse shaping
    out = upfirdn(RRC, symbols, up=SPS)
    n = len(symbols) * SPS
    wave, tail = out[:n].copy(), out[n:]
    wave[:len(tail)] += tail     
    return (wave / np.max(np.abs(wave)) * TX_AMPLITUDE).astype(np.complex64)


# receive
def to_symbols(x):
    #matched filter and CFO resistance
    y = fftconvolve(x, RRC, mode="same")
    y = y - np.mean(y)

    y4 = y**4
    cfo_coarse = np.angle(np.sum(y4[SPS:] * np.conj(y4[:-SPS]))) / (2 * np.pi * SPS / FS) / 4
    y = y * np.exp(-2j * np.pi * cfo_coarse * np.arange(len(y)) / FS)

    spectrum = np.abs(np.fft.fft(y**4, 4 * len(y)))
    cfo_fine = np.fft.fftfreq(4 * len(y), 1 / FS)[np.argmax(spectrum)] / 4
    y = y * np.exp(-2j * np.pi * cfo_fine * np.arange(len(y)) / FS)

    tau = np.argmax([np.mean(np.abs(y[t::SPS])**2) for t in range(SPS)])
    return y[tau::SPS]


def find_packets(z, period=PACKET_LEN):
    corr = np.abs(np.correlate(z, training(), "valid"))
    n = len(corr) // period
    first = np.argmax(corr[:n * period].reshape(n, period).sum(axis=0))
    starts = first + period * np.arange(n) - TRAIN_START
    return starts[(starts >= 0) & (starts + period <= len(z))]


def gain(z, start, seed=42):
    #determine the complex gain
    t, ref = start + TRAIN_START, training(seed)
    return np.vdot(ref, z[t:t + N2]) / np.vdot(ref, ref)


def receive(x):
    try:
        z = to_symbols(x)
        starts = find_packets(z)
        if len(starts) == 0:
            raise RuntimeError("No complete packets found in buffer")
        errors, sq_err = 0, 0.0
        for s in starts:
            eq = z[s + PAY_START:s + PAY_START + len(PAYLOAD)] / gain(z, s)
            bits = np.zeros(len(BITS), dtype=np.uint8)
            bits[0::2], bits[1::2] = eq.real < 0, eq.imag < 0
            errors += np.sum(bits != BITS)
            sq_err += np.sum(np.abs(eq - PAYLOAD)**2)
        evm = np.sqrt(sq_err / (len(starts) * len(PAYLOAD) * 2))
        return dict(ber=errors / (len(starts) * len(BITS)), snr_db=-20 * np.log10(evm), text=bytes(np.packbits(bits)).decode("ascii", "replace"))
    except Exception as e:
        print(f"     [receive debug] {type(e).__name__}: {e}")
        return dict(ber=0.5, snr_db=np.nan, text="")
    
