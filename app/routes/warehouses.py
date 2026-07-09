from fastapi import APIRouter, Depends

from .. import adapters
from ..security import get_current_user_id

router = APIRouter(prefix="/warehouses", tags=["warehouses"])


@router.get("")
def list_warehouses(user_id: int = Depends(get_current_user_id)):
    return adapters.list_warehouses()
