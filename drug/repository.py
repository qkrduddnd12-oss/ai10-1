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
    

    def filter_drugs(self, keyword: str = None, filters=None):
        query = self.db.query(drug.models.Drug)

        if keyword:
            p = f"%{keyword}%"
            query = query.filter(
                or_(
                    drug.models.Drug.drugnm.ilike(p),
                    drug.models.Drug.ingrkr.ilike(p),
                    drug.models.Drug.ingren.ilike(p),
                )
            )

        if filters:
            # shape / color / dosageForm → aspect(성상) 컬럼에서 검색
            if filters.shape:
                query = query.filter(drug.models.Drug.aspect.ilike(f"%{filters.shape}%"))
            if filters.color:
                query = query.filter(drug.models.Drug.aspect.ilike(f"%{filters.color}%"))
            if filters.dosageForm:
                query = query.filter(drug.models.Drug.aspect.ilike(f"%{filters.dosageForm}%"))
            # category → catego 컬럼에서 검색
            if filters.category:
                query = query.filter(drug.models.Drug.catego.ilike(f"%{filters.category}%"))

        print("query.all()",query.all())
        return query.all()
    