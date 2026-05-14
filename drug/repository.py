import logging
import drug.models
from sqlalchemy import or_
from sqlalchemy.orm import Session

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DrugRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_drugnm(self, drugnm: str):
        return (
            self.db.query(drug.models.Drug)
            .filter(drug.models.Drug.drugnm == drugnm)
            .first()
        )

    def find_by_catego(self, categories: list[str], exclude_drugnm: str = None):
        conditions = [drug.models.Drug.catego.like(f"%{c}%") for c in categories]
        query = self.db.query(drug.models.Drug).filter(or_(*conditions))
        if exclude_drugnm:
            query = query.filter(drug.models.Drug.drugnm != exclude_drugnm)
        return query.all()
    