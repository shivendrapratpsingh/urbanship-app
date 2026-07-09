"""Thin wrapper around Amazon's Shipping API v2 — ported from the original
Node connector's src/amazon/auth.js + client.js. Endpoints and field names
are taken directly from Amazon's published Shipping API v2 reference:
https://developer-docs.amazon.com/amazon-shipping/docs/shipping-api-v2-reference

Not connected to real Amazon credentials yet — that's the part only your
team can do (see README.md "What you still need to do").
"""
import time
from typing import Any

import httpx

from . import config

# Cache access tokens in memory so we don't hit Amazon's token endpoint on
# every single API call. Keyed by refresh token so this scales to multiple
# shippers later (see the docstring in the original auth.js for why).
_token_cache: dict[str, dict[str, Any]] = {}


class AmazonApiError(Exception):
    pass


async def get_access_token(refresh_token: str | None = None) -> str:
    refresh_token = refresh_token or config.amazon.refresh_token
    if not refresh_token:
        raise AmazonApiError(
            "No Amazon refresh token available. Either set AMAZON_REFRESH_TOKEN in .env "
            "for local testing, or pass a specific shipper's stored refresh token."
        )

    cached = _token_cache.get(refresh_token)
    if cached and cached["expires_at"] > time.time() + 60:
        return cached["access_token"]

    async with httpx.AsyncClient() as client:
        response = await client.post(
            config.amazon.token_url,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": config.amazon.client_id,
                "client_secret": config.amazon.client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        body = response.json()

    access_token = body["access_token"]
    _token_cache[refresh_token] = {
        "access_token": access_token,
        "expires_at": time.time() + body["expires_in"],
    }
    return access_token


async def _amazon_request(method: str, path: str, json_body: dict | None = None, refresh_token: str | None = None) -> dict:
    access_token = await get_access_token(refresh_token)

    headers = {"x-amz-access-token": access_token, "Content-Type": "application/json"}
    if config.amazon.business_id:
        headers["x-amzn-shipping-business-id"] = config.amazon.business_id

    url = f"{config.amazon.base_url}{path}"
    async with httpx.AsyncClient() as client:
        try:
            res = await client.request(method, url, headers=headers, json=json_body)
            res.raise_for_status()
            return res.json() if res.content else {}
        except httpx.HTTPStatusError as err:
            raise AmazonApiError(
                f"Amazon Shipping API error [{method} {path}] {err.response.status_code}: {err.response.text}"
            )


async def get_rates(shipment: dict, refresh_token: str | None = None) -> dict:
    """POST /shipping/v2/shipments/rates — result['payload']['rates'] is the
    list of quoted rate options; result['payload']['requestToken'] is needed
    later to actually purchase one of them."""
    return await _amazon_request("POST", "/shipping/v2/shipments/rates", {"shipment": shipment}, refresh_token)


async def purchase_shipment(rate_id: str, request_token: str, shipment_client_reference_id: str, refresh_token: str | None = None) -> dict:
    """POST /shipping/v2/shipments — produces a real label + tracking number."""
    return await _amazon_request(
        "POST",
        "/shipping/v2/shipments",
        {"rateId": rate_id, "requestToken": request_token, "shipmentClientReferenceId": shipment_client_reference_id},
        refresh_token,
    )


async def get_tracking(tracking_id: str, refresh_token: str | None = None) -> dict:
    """GET /shipping/v2/tracking — result['payload']['summary']['status'] and
    result['payload']['eventHistory'] are the live tracking status/events."""
    return await _amazon_request("GET", f"/shipping/v2/tracking?trackingId={tracking_id}", None, refresh_token)


async def cancel_shipment(shipment_id: str, refresh_token: str | None = None) -> dict:
    """PUT /shipping/v2/shipments/{shipmentId}/cancel"""
    return await _amazon_request("PUT", f"/shipping/v2/shipments/{shipment_id}/cancel", None, refresh_token)
