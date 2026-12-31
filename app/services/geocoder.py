"""Lightweight deterministic South African geocoder with zero external API keys."""

SA_LOCATIONS: dict[str, tuple[float, float]] = {
    "johannesburg": (-26.2041, 28.0473),
    "sandton": (-26.1076, 28.0567),
    "rosebank": (-26.1456, 28.0419),
    "soweto": (-26.2485, 27.8540),
    "midrand": (-25.9992, 28.1263),
    "pretoria": (-25.7479, 28.2293),
    "centurion": (-25.8603, 28.1894),
    "cape town": (-33.9249, 18.4241),
    "sea point": (-33.9175, 18.3865),
    "camps bay": (-33.9511, 18.3775),
    "stellenbosch": (-33.9321, 18.8602),
    "paarl": (-33.7342, 18.9621),
    "durban": (-29.8587, 31.0218),
    "umhlanga": (-29.7254, 31.0849),
    "pietermaritzburg": (-29.6006, 30.3794),
    "east london": (-33.0153, 27.9116),
    "mthatha": (-31.5889, 28.7844),
    "gqeberha": (-33.9608, 25.6022),
    "port elizabeth": (-33.9608, 25.6022),
    "bloemfontein": (-29.0852, 26.1596),
    "polokwane": (-23.8962, 29.4486),
    "mbombela": (-25.4753, 30.9694),
    "nelspruit": (-25.4753, 30.9694),
    "mthwalume": (-30.4167, 30.6667),
    "kimberley": (-28.7282, 24.7499),
    "rustenburg": (-25.6676, 27.2421),
    "george": (-33.9630, 22.4617),
    "knysna": (-34.0351, 23.0465),
    "gauteng": (-26.1456, 28.0419),
    "western cape": (-33.9249, 18.4241),
    "kwazulu-natal": (-29.8587, 31.0218),
    "eastern cape": (-32.2968, 26.4194),
}


#: The atelier's own coordinates. Only used as the *origin* of a delivery, never
#: as a guess for a customer's address.
ATELIER_COORDS: tuple[float, float] = (-30.4167, 30.6667)


def lookup_location(
    city: str | None = None, state: str | None = None, line1: str | None = None
) -> tuple[float, float] | None:
    """Return (lat, lng) for a recognised South African place, else None.

    A substring match is used on the raw text, so "12 Long Street, Cape Town"
    resolves through "cape town" even though the line is not exactly a city name.
    """
    for candidate in (line1, city, state):
        if not candidate:
            continue
        low = candidate.lower().strip()
        if low in SA_LOCATIONS:
            return SA_LOCATIONS[low]
        for key, coords in SA_LOCATIONS.items():
            if key in low:
                return coords
    return None


def geocode_address(
    city: str | None = None, state: str | None = None, line1: str | None = None
) -> tuple[float, float]:
    """Return (lat, lng) for an address.

    An address this table does not recognise returns ``(0.0, 0.0)`` rather than
    the atelier's coordinates. Silently placing an unrecognised address in
    Mthwalume made every delivery look like a short local hop and produced
    confident, wrong distances; a caller that has no position must be able to
    say so. Use ``lookup_location`` when a None is more convenient.
    """
    found = lookup_location(city=city, state=state, line1=line1)
    if found is not None:
        return found
    return (0.0, 0.0)
