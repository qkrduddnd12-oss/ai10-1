from fastapi import Query 
from fastapi import APIRouter, Depends, UploadFile, File
from drug.service import DrugService
from drug.dependencies import get_drug_service
from drug.schemas import DrugItem, DrugRequest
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

@router.get("/{query_id}")
def get_drug_by_query(
        query_id: str,
        service: DrugService = Depends(get_drug_service),
        db: Session = Depends(get_db)
    ):
    return service.get_drug_by_query(query_id, db)