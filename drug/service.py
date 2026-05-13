import logging
from sqlalchemy import text
from drug.models import Drug
from fastapi import UploadFile
from drug.mapper import get_sql
from drug.database import get_db
from drug.schemas import DrugItem
from sqlalchemy.orm import Session
from .predictor import *
from fastapi import Depends, HTTPException
from drug.repository import DrugRepository

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DrugService:

    def __init__(self, repository: DrugRepository):
        self.repository = repository
    
    async def upload_drug_img(self, image: UploadFile) -> str:
        contents = await image.read()
        result = predict_image(contents)
        print("result",result)
        with open(image.filename, "wb") as f:
            f.write(contents)
        logger.info(f"Image saved: {image.filename}")
        return image.filename

    # sql_mapper의 작성한 쿼리를 호출
    def get_drug_by_query(
            self,
            query_id: str, 
            params: dict = None
        ):
        # 1. XML에서 입력받은 query_id로 쿼리 문구 가져오기
        query_str = get_sql(query_id)
        print(query_str)
        # 2. 쿼리가 존재하지 않을 경우 처리
        if not query_str:
            raise HTTPException(status_code=404, detail=f"Query ID '{query_id}'를 찾을 수 없습니다.")
        
        # 3. 쿼리 실행 
        try:
            result_set = self.repository.db.execute(text(query_str), params or {})
            
            # 4. 결과 반환 (단건 조회용 fetchone 혹은 다건 조회용 fetchall)
            # 쿼리 성격에 따라 선택하거나, 일단 모두 fetchall로 받아 리스트로 반환하는 것이 범용적입니다.
            rows = result_set.fetchall()
            
            if not rows:
                return {"message": "데이터가 없습니다.", "query_id": query_id}
                
            return [dict(row._mapping) for row in rows]
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"쿼리 실행 중 오류 발생: {str(e)}")
    