from fastapi import APIRouter, Depends

from .. import adapters
from ..security import get_current_user_id

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("")
def get_analytics(user_id: int = Depends(get_current_user_id)):
    return adapters.get_analytics(user_id)
