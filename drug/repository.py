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
    

    def filter_drugs(self, keyword: str = None, category: str = None):
            # 기본 쿼리 생성: Drug 테이블의 모든 데이터를 조회할 준비
            query = self.db.query(drug.models.Drug)

            if keyword:
                search_pattern = f"%{keyword}%"  # 부분 일치를 위한 와일드카드 설정
                query = query.filter(
                    or_(
                        drug.models.Drug.drugnm.ilike(search_pattern),  # 제품명 검색 
                        drug.models.Drug.ingrkr.ilike(search_pattern),  # 한글 성분명 검색
                        drug.models.Drug.ingren.ilike(search_pattern)   # 영문 성분명 검색
                    )
                )

            # 2. 카테고리가 있을 경우: 카테고리 컬럼에서 해당 단어 포함 여부 필터링
            if category:
                query = query.filter(drug.models.Drug.catego.like(f"%{category}%"))

            # 최종 쿼리 실행 후 결과 리스트 반환
            return query.all()
    