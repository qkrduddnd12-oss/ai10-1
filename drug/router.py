from fastapi import Query 
from fastapi import APIRouter, Depends
from drug.service import DrugService
from drug.dependencies import get_drug_service
from drug.dependencies import get_current_user_id
from drug.schemas import DrugItem, DrugRequest

router = APIRouter(prefix="/drugs", tags=["drug"])

# GET /drug_metadata
@router.get("drug_metadata", response_model=DrugItem)
def get_drug_metadata(user_id: int = Depends(get_current_user_id), request: DrugRequest = Depends(), service: DrugService = Depends(get_drug_service)):
    request.user_id = user_id
    return service.get_all_todos(request)