import logging
import drug.models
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
    