from urllib.parse import quote_plus


def google_maps_url(address: str | None = None, lat: float | None = None, lng: float | None = None) -> str:
    if lat is not None and lng is not None:
        return f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lng:.6f}"
    if address:
        return f"https://www.google.com/maps/search/?api=1&query={quote_plus(address)}"
    return "https://www.google.com/maps"


def osm_url(lat: float, lng: float, zoom: int = 14) -> str:
    return f"https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lng:.6f}#map={zoom}/{lat:.6f}/{lng:.6f}"


def osm_embed_url(lat: float, lng: float, delta: float = 0.015) -> str:
    bbox = f"{lng - delta:.6f},{lat - delta:.6f},{lng + delta:.6f},{lat + delta:.6f}"
    return f"https://www.openstreetmap.org/export/embed.html?bbox={bbox}&layer=mapnik&marker={lat:.6f},{lng:.6f}"
