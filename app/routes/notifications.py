from fastapi import APIRouter, Depends

from .. import adapters
from ..security import get_current_user_id

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(user_id: int = Depends(get_current_user_id)):
    return adapters.list_notifications(user_id)


@router.post("/read-all")
def mark_all_read(user_id: int = Depends(get_current_user_id)):
    adapters.mark_all_notifications_read(user_id)
    return {"ok": True}


@router.post("/{notification_id:int}/read")
def mark_read(notification_id: int, user_id: int = Depends(get_current_user_id)):
    adapters.mark_notification_read(user_id, notification_id)
    return {"ok": True}
