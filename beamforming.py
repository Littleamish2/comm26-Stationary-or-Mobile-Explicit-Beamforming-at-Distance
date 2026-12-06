import numpy as np


def mrc_weights(rx0, rx1):
    """Maximum ratio combining weights. X = [rx0; rx1] is ~rank 1 for one transmitter, so the first
    left singular vector of X is the channel h / ||h|| (up to a phase)."""
    X = np.vstack([rx0 - np.mean(rx0), rx1 - np.mean(rx1)])   # remove DC
    U, _, _ = np.linalg.svd(X, full_matrices=False)
    return U[:, 0]


def apply_weights(rx0, rx1, w):
    return np.conj(w[0]) * rx0 + np.conj(w[1]) * rx1
