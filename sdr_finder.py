import iio


def find_pluto():
    """URI of the first PlutoSDR found (network preferred over USB)."""
    plutos = [uri for uri, desc in iio.scan_contexts().items() if "pluto" in f"{uri} {desc}".lower()]
    if not plutos:
        raise RuntimeError("No PlutoSDR found")
    return sorted(plutos, key=lambda uri: not uri.startswith("ip:"))[0]
