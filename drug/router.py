from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Query, HTTPException, Request
from drug.service import DrugService
from drug.dependencies import get_drug_service

router = APIRouter(prefix="/drugs", tags=["drug"])

# User Image Upload
@router.post("/upload_drug_img")
async def upload_drug_img(
    image: UploadFile = File(...),
    service: DrugService = Depends(get_drug_service)
):
    return await service.upload_drug_img(image)

# 검색 필터 API
@router.get("/select_drug")
def select_drug(
    keyword: Optional[str] = Query(None),
    catego: Optional[str] = Query(None),
    shcate: Optional[str] = Query(None),
    clcate: Optional[str] = Query(None),
    dfcate: Optional[str] = Query(None),
    service: DrugService = Depends(get_drug_service)
):
    if not any([keyword, catego, shcate, clcate, dfcate]):
        return {"status": "success", "count": 0, "data": []}

    try:
        results = service.filter_drugs(keyword=keyword, catego=catego, shcate=shcate, clcate=clcate, dfcate=dfcate)
        return {"status": "success", "count": len(results), "data": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail="서버 내부 오류로 검색에 실패했습니다.")

# 약품 상세 조회 API
@router.get("/detail")
def get_drug_detail(
    drugcd: str = Query(...),
    service: DrugService = Depends(get_drug_service)
):
    result = service.get_drug_detail(drugcd)
    print({"status": "success", "data": result})
    return {"status": "success", "data": result}

@router.get("/{query_id}")
def get_drug_by_query(
    query_id: str,
    request: Request,
    service: DrugService = Depends(get_drug_service)
):
    params = dict(request.query_params)
    return service.get_drug_by_query(query_id, params)
