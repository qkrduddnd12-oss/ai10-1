# drug/dependencies.py
from fastapi import Depends
from sqlalchemy.orm import Session
from drug.database import get_db
from drug.repository import DrugRepository
from drug.service import DrugService

def get_drug_service(db: Session = Depends(get_db)) -> DrugService:
    repository = DrugRepository(db)
    return DrugService(repository)