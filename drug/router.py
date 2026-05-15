import logging
from pydantic import BaseModel
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from drug.service import DrugService
from drug.dependencies import get_drug_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/drugs", tags=["drug"])

# User Image Upload
@router.post("/upload_drug_img")
async def upload_drug_img(
    image: UploadFile = File(...),
    service: DrugService = Depends(get_drug_service)
):
    return await service.upload_drug_img(image)


class DrugFilters(BaseModel):
    shape: Optional[str] = None
    color: Optional[str] = None
    dosageForm: Optional[str] = None
    category: Optional[str] = None

class DrugSearchRequest(BaseModel):
    keyword: Optional[str] = None
    filters: Optional[DrugFilters] = None

# 검색 필터 API
@router.post("/select_drug")
def select_drug(
    request: DrugSearchRequest,
    service: DrugService = Depends(get_drug_service)
):
    print("request",request)
    try:
        results = service.filter_drugs(
            keyword=request.keyword,
            filters=request.filters,
        )
        return {
            "status": "success",
            "count": len(results),
            "data": results,
        }
    except Exception as e:
        logger.error(f"검색 중 오류 발생: {e}")
        raise HTTPException(status_code=500, detail="서버 내부 오류로 검색에 실패했습니다.")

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