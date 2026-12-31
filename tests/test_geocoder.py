"""M5: the geocoder never invents a location for an address it does not know."""

from __future__ import annotations

import pytest

from app.services.geocoder import (
    ATELIER_COORDS,
    SA_LOCATIONS,
    geocode_address,
    lookup_location,
)


@pytest.mark.parametrize("city", ["Cape Town", "Durban", "Johannesburg", "Pretoria", "Mthwalume"])
def test_known_cities_resolve(city):
    assert geocode_address(city=city) == SA_LOCATIONS[city.lower()]


def test_a_street_line_resolves_through_the_city_name_inside_it():
    coords = geocode_address(line1="12 Long Street, Cape Town")
    assert coords == SA_LOCATIONS["cape town"]


def test_an_unrecognised_address_does_not_point_at_the_atelier():
    coords = geocode_address(city="Atlantis", state="Nowhere", line1="1 Unmade Road")
    assert coords == (0.0, 0.0)
    assert coords != ATELIER_COORDS


def test_lookup_returns_none_when_nothing_matches():
    assert lookup_location(city="Atlantis") is None
    assert lookup_location() is None
    assert lookup_location(city=None, state=None, line1=None) is None


def test_lookup_finds_a_place():
    assert lookup_location(city="Durban") == SA_LOCATIONS["durban"]


def test_empty_strings_do_not_crash():
    assert geocode_address(city="", state="", line1="") == (0.0, 0.0)
