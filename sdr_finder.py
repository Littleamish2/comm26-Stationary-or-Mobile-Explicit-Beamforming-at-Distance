"""Cross-platform discovery helpers for Analog Devices PlutoSDR devices.

Requires:
    pip install pyadi-iio pylibiio

The native libiio library and its USB/network backends must also be installed
for the current operating system.
"""

from __future__ import annotations

import iio


def find_pluto(*, prefer_network: bool = True, verbose: bool = True) -> str:
    """Return an IIO URI for the first discovered PlutoSDR.

    Args:
        prefer_network: Prefer an IP-based URI when both network and USB
            contexts are available. Set False to prefer USB.
        verbose: Print discovered contexts and the selected Pluto.

    Returns:
        An IIO URI suitable for ``adi.Pluto(uri=...)``, e.g. ``ip:192.168.2.1``
        or a USB URI reported by libiio.

    Raises:
        RuntimeError: If scanning fails or no PlutoSDR is discovered.
    """
    try:
        contexts = iio.scan_contexts()
    except Exception as exc:
        raise RuntimeError(
            "libiio could not scan for devices. Check that the native "
            "libiio library and the appropriate USB/network backend are installed."
        ) from exc

    if not contexts:
        raise RuntimeError(
            "No IIO contexts found. Check the PlutoSDR connection, power, "
            "network address, and libiio backends."
        )

    if verbose:
        print("Discovered IIO contexts:")
        for uri, description in contexts.items():
            print(f"  {uri}: {description}")

    # Match either the context description or URI; libiio versions/backends
    # can describe the Pluto differently.
    pluto_contexts = [
        (str(uri), str(description))
        for uri, description in contexts.items()
        if "pluto" in f"{uri} {description}".lower()
    ]

    if not pluto_contexts:
        raise RuntimeError(
            "IIO contexts were found, but none identified itself as a PlutoSDR. "
            "Review the context list above. If necessary, pass an explicit URI "
            "to adi.Pluto(uri=...)."
        )

    def is_network(item: tuple[str, str]) -> bool:
        return item[0].lower().startswith("ip:")

    # Prefer the requested transport, then fall back to another discovered URI.
    preferred = [
        item for item in pluto_contexts
        if is_network(item) == prefer_network
    ]
    selected = (preferred or pluto_contexts)[0]
    uri, description = selected

    if verbose:
        print(f"Selected PlutoSDR: {description} ({uri})")

    return uri
