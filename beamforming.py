import numpy as np

# Constants
C = 299792458.0 # Speed of light (m/s)
FC = 915e6 # Carrier frequency (Hz)
WAVELENGTH = C/FC 
D = WAVELENGTH/2 # Distance between antennas

 # Wrap phase (radians) to (-pi, pi] 
def _wrap(phase: float | np.ndarray) -> float | np.ndarray:
    return np.angle(np.exp(1j * phase))

# Signal coming from theta degrees, antenna 0 is the reference: zero phase -> element 0 = 1
#                                   antenna 1: element 1 = exp{j * phase difference}
def steering_vector(theta, d: float = D, wavelength: float = WAVELENGTH) -> np.ndarray:
    theta_rad = np.deg2rad(np.atleast_1d(np.asarray(theta, dtype=float)))
    phase_dif = -2 * np.pi * (d / wavelength) * np.sin(theta_rad)
    a = np.vstack([np.ones_like(phase_dif), np.exp(1j * phase_dif)])
    if np.ndim(theta) == 0:
        return a[:,0]  # shape  (2,)
    else: 
        return a # shape (2, A) for A angles

'''
Hardware calibration: find the phase offset between receivers, use the offset to adjust RX1 (RX0 is the reference)
'''
# Find hardware phase offset of RX1 relative to RX0 (rads)
def estimate_phase_offset_hardware(rx0: np.ndarray, rx1: np.ndarray, theta: float = 0.0, d: float = D) -> float:
    expected_offset = np.angle(steering_vector(theta, d))
    measured_offset = np.angle(np.mean(rx1 * np.conj(rx0)))
    return float(_wrap(measured_offset - expected_offset))

# Use estimated offset to adjust RX1
def fix_hardware_offset(rx1: np.ndarray, offset: float) -> np.ndarray:
    return rx1 * np.exp(-1j * offset)

'''
Direction of Arrival: figure out which direction the trasmitter is
'''
def estimate_direction(rx0: np.ndarray, rx1: np.ndarray, d: float = D, wavelength: float = WAVELENGTH) -> float:
    phase = np.angle(np.mean(rx1 * np.conj(rx0)))
    sin_theta = -phase * wavelength / (2 * np.pi * d)
    return float(np.rad2deg(np.arcsin(np.clip(sin_theta, -1.0, 1.0))))

'''
Combine Channels: combine RX0 and RX1 using weights
'''
def apply_weights(rx0: np.ndarray, rx1: np.ndarray, w: np.ndarray) -> np.ndarray:
    return ( np.conj(w[0]) * rx0 ) + ( np.conj(w[1]) * rx1 )

    
'''
Maximum Ratio Combining
'''