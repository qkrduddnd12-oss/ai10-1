import logging
from pydantic import BaseModel
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Query, HTTPException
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

class DrugSearchRequest(BaseModel):
    keyword: Optional[str] = None
    category: Optional[str] = None

# 검색 필터 API
@router.post("/select_drug") 
def select_drug(
    request: DrugSearchRequest,
    # Depends: 실행 시점에 필요한 Service 객체를 자동으로 생성하여 주입
    service: DrugService = Depends(get_drug_service)
):
    try:
        # Service의 검색 함수 호출
        print("keyword, category", request.keyword, request.category)
        results = service.filter_drugs(keyword=request.keyword, category=request.category)
        
        # 최종 결과 반환
        return {
            "status": "success",
            "count": len(results), # 검색된 개수
            "data": results        # 실제 약물 정보 리스트
        }
    except Exception as e:
        # 예기치 못한 에러 발생 시 로그를 남기고 500 에러 응답
        # logger.error(f"검색 중 오류 발생: {str(e)}")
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