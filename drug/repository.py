import logging
import drug.models
from sqlalchemy import or_
from sqlalchemy.orm import Session

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DrugRepository:
    def __init__(self, db: Session):
        self.db = db

    def find_by_drugcd(self, drugcd: str):
        return (
            self.db.query(drug.models.Drug)
            .filter(drug.models.Drug.drugcd == drugcd)
            .first()
        )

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
    

    def filter_drugs(self, keyword: str = None, catego: str = None, shcate: str = None, clcate: str = None, dfcate: str = None):
        query = self.db.query(drug.models.Drug)
        print("keyword, catego, shcate, clcate, dfcate",keyword, catego, shcate, clcate, dfcate)
        if keyword:
            search_pattern = f"%{keyword}%"
            query = query.filter(
                or_(
                    drug.models.Drug.drugnm.ilike(search_pattern),
                    drug.models.Drug.ingrkr.ilike(search_pattern),
                    drug.models.Drug.ingren.ilike(search_pattern),
                )
            )

        if catego:
            query = query.filter(drug.models.Drug.catego.ilike(f"%{catego}%"))
        if shcate:
            query = query.filter(drug.models.Drug.shcate.ilike(f"%{shcate}%"))
        if clcate:
            query = query.filter(drug.models.Drug.clcate.ilike(f"%{clcate}%"))
        if dfcate:
            query = query.filter(drug.models.Drug.dfcate.ilike(f"%{dfcate}%"))

        return query.order_by(drug.models.Drug.drugnm).all()
    