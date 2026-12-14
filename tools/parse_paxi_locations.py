#!/usr/bin/env python3
"""
Parse the PAXI locations markdown directory and emit Python dict entries
for app/data/pep_stores.py.

Usage:
    python parse_paxi_locations.py "kzn_south_coast_to_durban_paxi_locations_directory.md" > pep_stores_entries.py

Then copy the emitted entries into PEP_STORES in app/data/pep_stores.py.
You'll still need lat/lng per store (the markdown has Google Maps encoded
place IDs, not raw coordinates). The script uses city-based approximations
as placeholders — replace them with real coords when you have them.
"""

import re
import sys
from pathlib import Path

# Approximate lat/lng per KZN city (placeholder — replace with real coords)
CITY_COORDS = {
    "port edward": (-31.0631, 30.2226),
    "margate": (-30.8641, 30.3606),
    "ramsgate": (-30.8436, 30.3760),
    "shelly beach": (-30.7239, 30.3629),
    "port shepstone": (-30.7415, 30.4491),
    "gamalakhe": (-30.7836, 30.4930),
    "izingolweni": (-30.9083, 30.2959),
    "ezingolweni": (-30.9083, 30.2959),
    "hibberdene": (-30.5789, 30.5803),
    "mthwalume": (-30.4167, 30.6667),
    "umzinto": (-30.5333, 30.6000),
    "scottburgh": (-30.2833, 30.7500),
    "umkomaas": (-30.2000, 30.6000),
    "kingsburgh": (-30.0333, 30.8333),
    "winklespruit": (-30.0333, 30.8333),
    "doonside": (-29.9500, 30.8833),
    "amanzimtoti": (-30.0500, 30.8667),
    "umbogintwini": (-30.0667, 30.8833),
    "isipingo": (-29.9333, 30.9333),
    "umlazi": (-29.9638, 30.8921),
    "chatsworth": (-29.8833, 30.9000),
    "bluff": (-29.9167, 31.0000),
    "wentworth": (-29.9167, 31.0000),
    "montclair": (-29.8500, 30.9833),
    "sea view": (-29.8833, 30.9167),
    "durban central": (-29.8587, 31.0218),
    "durban": (-29.8587, 31.0218),
    "berea": (-29.8333, 31.0167),
    "greyville": (-29.8333, 31.0167),
    "overport": (-29.8333, 31.0167),
    "glenwood": (-29.8500, 30.9833),
    "umbilo": (-29.8667, 30.9833),
    "musgrave": (-29.8333, 31.0167),
    "pinetown": (-29.8167, 30.8500),
    "westville": (-29.8333, 30.9333),
    "hillcrest": (-29.7500, 30.8333),
    "hammarsdale": (-29.7000, 30.7167),
    "phoenix": (-29.6667, 30.9500),
    "kwamashu": (-29.7000, 31.0000),
    "inanda": (-29.7000, 30.9500),
    "umhlanga": (-29.7254, 31.0849),
    "verulam": (-29.6500, 31.0500),
    "tongaat": (-29.5500, 31.0500),
    "ballito": (-29.5333, 31.2167),
}


def slugify(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "store"


def coords_for_city(city: str | None) -> tuple[float, float]:
    if not city:
        return (-29.8587, 31.0218)  # Durban fallback
    key = city.strip().lower()
    if key in CITY_COORDS:
        return CITY_COORDS[key]
    for k, v in CITY_COORDS.items():
        if k in key or key in k:
            return v
    return (-29.8587, 31.0218)


def parse_store_blocks(text: str) -> list[dict[str, str]]:
    """Split the markdown into individual store blocks."""
    # A new store starts at a line like "### PEP ... Store Name"
    pattern = re.compile(r"^###\s+(.+?)(?:\s*\|\s*Code:\s*`([^`]+)`)?\s*$", re.MULTILINE)
    matches = list(pattern.finditer(text))

    blocks = []
    for i, m in enumerate(matches):
        name = m.group(1).strip()
        paxi_code = m.group(2)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end]
        blocks.append({"name": name, "paxi_code": paxi_code, "body": body})
    return blocks


def extract_field(body: str, label: str) -> str | None:
    """Extract a field like '**Phone:** 031 xxx' from a store block."""
    patterns = [
        rf"\*\*{re.escape(label)}\*\*\s*([^\n|]+)",
        rf"{re.escape(label)}:\s*([^\n|]+)",
    ]
    for pat in patterns:
        m = re.search(pat, body, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    return None


def extract_address(body: str) -> str | None:
    m = re.search(r"\*\*Address:\*\*\s*([^\n]+)", body, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    # Fallback: look for Address: anywhere
    m = re.search(r"Address:\s*([^\n]+)", body, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None


def extract_city(address: str | None) -> str | None:
    if not address:
        return None
    # Address typically ends with "City, 4240" or "City 4240"
    parts = [p.strip() for p in address.split(",")]
    if len(parts) >= 2:
        return parts[-2]
    return None


def extract_postal(address: str | None) -> str | None:
    if not address:
        return None
    m = re.search(r"\b(\d{4})\b", address)
    if m:
        return m.group(1)
    return None


def format_hours(body: str) -> str:
    hours = extract_field(body, "Operating Hours")
    if hours:
        return hours.replace(" | ", " · ")
    return "Hours not listed"


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python parse_paxi_locations.py <markdown_file>", file=sys.stderr)
        sys.exit(1)

    text = Path(sys.argv[1]).read_text(encoding="utf-8")
    blocks = parse_store_blocks(text)

    print("# --- Auto-parsed PAXI locations (review lat/lng before production) ---")
    for b in blocks:
        name = b["name"]
        sid = slugify(name)
        address = extract_address(b["body"])
        city = extract_city(address)
        postal = extract_postal(address)
        phone = extract_field(b["body"], "Phone") or extract_field(b["body"], "phone")
        hours = format_hours(b["body"])
        lat, lng = coords_for_city(city)

        # Split address into line1 / line2
        line1 = address or ""
        line2 = None
        if address and "," in address:
            parts = [p.strip() for p in address.split(",")]
            if len(parts) >= 2:
                line1 = parts[0]
                line2 = ", ".join(parts[1:-1]) if len(parts) > 2 else parts[-2]

        print("    {")
        print(f'        "id": "pep-{sid}",')
        print(f'        "name": {name!r},')
        if line1:
            print(f'        "line1": {line1!r},')
        if line2:
            print(f'        "line2": {line2!r},')
        if city:
            print(f'        "city": {city!r},')
        print(f'        "province": "KwaZulu-Natal",')
        if postal:
            print(f'        "postal": {postal!r},')
        print(f'        "country": "South Africa",')
        if phone:
            print(f'        "phone": {phone!r},')
        print(f'        "lat": {lat},')
        print(f'        "lng": {lng},')
        print(f'        "hours": {hours!r},')
        print("    },")


if __name__ == "__main__":
    main()
