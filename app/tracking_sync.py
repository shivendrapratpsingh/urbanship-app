"""Background job — pulls the latest tracking status from Amazon for every
open shipment and saves it locally, so the app's data stays in sync with
what Amazon and the carrier show. Ported from the Node connector's
src/jobs/syncTracking.js (same polling approach, see that file's docstring
for why polling instead of webhooks)."""
import asyncio
import json

from . import adapters, amazon, config


async def sync_once() -> None:
    for shipment in adapters.get_open_shipments():
        try:
            result = await amazon.get_tracking(shipment["amazon_tracking_id"])
            summary = result.get("payload", {}).get("summary", {})
            events = result.get("payload", {}).get("eventHistory", [])

            if summary.get("status"):
                adapters.update_shipment_status(shipment["amazon_tracking_id"], summary["status"])

            for evt in events:
                location = json.dumps(evt["location"]) if evt.get("location") else None
                adapters.record_tracking_event_if_new(shipment["id"], evt["eventCode"], location, evt["eventTime"])
        except Exception as err:
            # Don't let one bad shipment stop the rest of the batch.
            print(f"[tracking_sync] Failed for {shipment['package_client_reference_id']}: {err}")


async def start_tracking_sync_job() -> None:
    minutes = config.tracking.sync_interval_minutes
    print(f"[tracking_sync] Scheduled every {minutes} minute(s).")
    while True:
        await asyncio.sleep(minutes * 60)
        await sync_once()
