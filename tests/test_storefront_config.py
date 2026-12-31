"""The storefront config the web and mobile clients actually consume."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.config import settings
from tests.conftest import login_as


@pytest.mark.asyncio
async def test_storefront_config_exposes_the_payment_flags(client: AsyncClient):
    res = await client.get("/api/v1/storefront/config")
    assert res.status_code == 200
    data = res.json()

    assert data["payment_methods"] == ["stripe", "ozow"]
    assert data["stripe_enabled"] is False  # no keys in the test environment
    # The sandbox flags are what let the UI decide whether the simulation may
    # be offered at all.
    assert data["sandbox_payments"] is True
    assert data["ozow_simulated"] is True


@pytest.mark.asyncio
async def test_storefront_config_hides_the_simulation_in_production(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    monkeypatch.setattr(settings, "STRIPE_SECRET", "sk_test_live_like")

    res = await client.get("/api/v1/storefront/config")
    data = res.json()
    assert data["sandbox_payments"] is False
    assert data["ozow_simulated"] is False
    assert data["stripe_enabled"] is True


@pytest.mark.asyncio
async def test_payouts_are_labelled_as_an_estimate(client: AsyncClient):
    headers = await login_as(client, "seller@mpinge.test")
    res = await client.get("/api/v1/admin/payouts", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()

    # The UI must not be able to imply a payout was executed.
    assert data["estimate_only"] is True
    assert data["payouts_executed"] is False
    assert "estimated_processing_fees" in data["summary"]
    assert "estimated_net_available" in data["summary"]
    assert "processing_fees" not in data["summary"]
