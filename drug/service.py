import io
import logging
import sys, os
from . import predictor
from sqlalchemy import text
from drug.models import Drug
from fastapi import UploadFile
from drug.mapper import get_sql
from drug.database import get_db
from drug.schemas import DrugItem
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException
from drug.repository import DrugRepository
from PIL import Image
import pillow_heif

pillow_heif.register_heif_opener()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def convert_to_jpeg(contents: bytes, filename: str) -> tuple[bytes, str]:
    if filename.lower().endswith(".heic"):
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG")
        return buffer.getvalue(), filename.rsplit(".", 1)[0] + ".jpg"
    return contents, filename

class DrugService:

    def __init__(self, repository: DrugRepository):
        self.repository = repository

    async def upload_drug_img(self, image: UploadFile) -> dict:
        contents = await image.read()
        contents, filename = convert_to_jpeg(contents, image.filename)
        result = predictor.predict_image(contents)
        logger.info(f"predict result: {result}")

        if not result:
            raise HTTPException(status_code=422, detail="약품을 인식하지 못했습니다.")

        drugnm = result["tag"]
        drug = self.repository.find_by_drugnm(drugnm)

        if not drug:
            raise HTTPException(status_code=404, detail=f"약품 정보를 찾을 수 없습니다: {drugnm}")
        
        drug_info = self._get_drug_info(drug)
        same_catego_drugs = self._get_same_catego_drugs(drug.catego, drug.drugnm)
        print("same_catego_drugs",same_catego_drugs)
        print({
            **drug_info,
            "probability": result["probability"],
            "same_catego_drugs": same_catego_drugs,
        })
        return {
            **drug_info,
            "probability": result["probability"],
            "same_catego_drugs": same_catego_drugs,
        }

    def _get_drug_info(self, drug) -> dict:
        fields = [
            "drugcd", "drugnm", "ingrkr", "ingren", "catego",
            "remark", "effect", "dosage", "precau", "guides",
            "imgurl", "doping", "durinf", "aspect",
        ]
        return {field: getattr(drug, field) for field in fields}

    def _get_same_catego_drugs(self, catego: str, exclude_drugnm: str) -> list:
        if not catego:
            return []
        categories = [c.strip() for c in catego.split(",") if c.strip()]
        drugs = self.repository.find_by_catego(categories, exclude_drugnm)
        seen = set()
        result = []
        for d in drugs:
            if d.drugnm and d.drugnm not in seen:
                seen.add(d.drugnm)
                result.append(d.drugnm)
        return result

    # sql_mapper의 작성한 쿼리를 호출
    def get_drug_by_query(
        query_id: str, 
        code: str = None, 
        db: Session = Depends(get_db)
    ):
        # 1. XML에서 입력받은 query_id로 쿼리 문구 가져오기
        query_str = get_sql(query_id)
        
        # 2. 쿼리가 존재하지 않을 경우 처리
        if not query_str:
            raise HTTPException(status_code=404, detail=f"Query ID '{query_id}'를 찾을 수 없습니다.")
        
        # 3. 쿼리 실행 (code가 있을 때와 없을 때 유연하게 대응)
        # :drug_code 바인딩 변수가 쿼리에 있을 경우를 위해 dict 전달
        params = {"drug_code": code} if code else {}
        
        try:
            result_set = db.execute(text(query_str), params)
            
            # 4. 결과 반환 (단건 조회용 fetchone 혹은 다건 조회용 fetchall)
            # 쿼리 성격에 따라 선택하거나, 일단 모두 fetchall로 받아 리스트로 반환하는 것이 범용적입니다.
            rows = result_set.fetchall()
            
            if not rows:
                return {"message": "데이터가 없습니다.", "query_id": query_id}
                
            return [dict(row._mapping) for row in rows]
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"쿼리 실행 중 오류 발생: {str(e)}")
        


    def get_drug_detail(self, drugcd: str) -> dict:
        drug = self.repository.find_by_drugcd(drugcd)
        if not drug:
            raise HTTPException(status_code=404, detail=f"약품을 찾을 수 없습니다: {drugcd}")
        return {
            **self._get_drug_info(drug),
            "same_catego_drugs": self._get_same_catego_drugs(drug.catego, drug.drugnm),
        }

    def filter_drugs(self, keyword: str = None, category: str = None) -> list:
        """
        검색 필터 로직: Repository에서 가져온 DB 객체를 클라이언트용 데이터로 변환합니다.
        """
        # 1. DB에서 조건에 맞는 약물 객체 리스트 조회
        drugs = self.repository.filter_drugs(keyword, category)
        
        # 2. _get_drug_info 메서드를 사용하여 각 객체를 딕셔너리 형태로 변환하여 반환
        # (API 응답 시 에러를 방지하고 필요한 필드만 깔끔하게 전달하기 위함)
        return [self._get_drug_info(d) for d in drugs]
    