import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import adapters, amazon
from ..security import get_current_user_id

router = APIRouter(prefix="/shipments", tags=["shipments"])


@router.get("")
def list_shipments(status: Optional[str] = None, q: Optional[str] = None, user_id: int = Depends(get_current_user_id)):
    return adapters.list_shipments(user_id, status, q)


@router.get("/{shipment_id:int}")
def get_shipment(shipment_id: int, user_id: int = Depends(get_current_user_id)):
    shipment = adapters.get_shipment_by_id(user_id, shipment_id)
    if not shipment:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


class QuoteBody(BaseModel):
    originCountry: str
    destinationCountry: str
    weightKg: float
    dimensions: dict | None = None
    shipFrom: dict | None = None
    shipTo: dict | None = None
    items: list | None = None
    weightUnit: str = "kilogram"


@router.post("/quote")
async def quote(body: QuoteBody, user_id: int = Depends(get_current_user_id)):
    # Your own rate card lookup doesn't depend on Amazon being configured —
    # if this fails, it's a real error (bad request), so it still 500s.
    try:
        local_rate = adapters.calculate_rate(body.originCountry, body.destinationCountry, body.weightKg)
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))

    # Amazon's live rates need real LWA credentials + a full shipFrom/shipTo
    # address, which may not exist yet. Don't let that block returning your
    # own rate — degrade gracefully instead.
    amazon_rates: list = []
    amazon_request_token = None
    amazon_error = None
    try:
        amazon_response = await amazon.get_rates(
            {
                "shipFrom": body.shipFrom,
                "shipTo": body.shipTo,
                "packages": [
                    {
                        "dimensions": body.dimensions,
                        "weight": {"unit": body.weightUnit, "value": body.weightKg},
                        "insuredValue": {"unit": "INR", "value": 0},
                        "packageClientReferenceId": f"quote-{int(time.time() * 1000)}",
                        "items": body.items or [],
                    }
                ],
                "channelDetails": {"channelType": "EXTERNAL"},
            }
        )
        amazon_rates = amazon_response.get("payload", {}).get("rates", [])
        amazon_request_token = amazon_response.get("payload", {}).get("requestToken")
    except Exception as err:
        amazon_error = str(err)

    return {"yourRate": local_rate, "amazonRates": amazon_rates, "amazonRequestToken": amazon_request_token, "amazonError": amazon_error}


class BookBody(BaseModel):
    packageClientReferenceId: str
    amazonOrderId: str | None = None
    originCountry: str
    destinationCountry: str
    weightKg: float
    rateId: str | None = None
    requestToken: str | None = None


@router.post("")
async def book_shipment(body: BookBody, user_id: int = Depends(get_current_user_id)):
    try:
        adapters.create_local_shipment(
            user_id, body.packageClientReferenceId, body.amazonOrderId,
            body.originCountry, body.destinationCountry, body.weightKg,
        )

        purchase_response = await amazon.purchase_shipment(body.rateId, body.requestToken, body.packageClientReferenceId)

        amazon_shipment_id = purchase_response.get("payload", {}).get("shipmentId")
        documents = purchase_response.get("payload", {}).get("packageDocumentDetails", [])
        amazon_tracking_id = documents[0].get("trackingId") if documents else None

        adapters.attach_amazon_ids(body.packageClientReferenceId, amazon_shipment_id, amazon_tracking_id)

        return {"shipmentId": amazon_shipment_id, "trackingId": amazon_tracking_id, "documents": documents}
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))


@router.get("/{tracking_id}/tracking")
async def get_tracking(tracking_id: str, user_id: int = Depends(get_current_user_id)):
    try:
        result = await amazon.get_tracking(tracking_id)
        return result.get("payload", {})
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))
