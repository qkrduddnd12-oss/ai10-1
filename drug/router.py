from pydantic import BaseModel
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, UploadFile, File
from drug.service import DrugService
from drug.dependencies import get_drug_service
from drug.database import get_db
from sqlalchemy.orm import Session

router = APIRouter(prefix="/drugs", tags=["drug"])

# User Image Upload
@router.post("/upload_drug_img")
async def upload_drug_img(
    image: UploadFile = File(...),
    service: DrugService = Depends(get_drug_service)
):
    return await service.upload_drug_img(image)  # image 전달

# JSON으로 받을 데이터 구조 정의
class QueryRequest(BaseModel):
    params: Optional[Dict[str, Any]] = {}

@router.post("/{query_id}")
def get_drug_by_query(
        query_id: str,
        request_data: QueryRequest = None,
        service: DrugService = Depends(get_drug_service),
    ):
    params = request_data.params if request_data and request_data.params else {}
    return service.get_drug_by_query(query_id, params)