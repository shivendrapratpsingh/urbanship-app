from fastapi import APIRouter, Depends

from .. import adapters
from ..security import get_current_user_id

router = APIRouter(prefix="/carriers", tags=["carriers"])


@router.get("")
def list_carriers(user_id: int = Depends(get_current_user_id)):
    return adapters.list_carriers()
