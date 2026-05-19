from sqlalchemy import Column, String
from drug.database import Base

class Drug(Base):
    __tablename__ = "drug"  # 테이블명
    drugcd  = Column(String, primary_key=True, nullable=False)  # 약품 코드
    drugnm  = Column(String, nullable=True)   # 약품명
    ingrkr  = Column(String, nullable=True)   # 성분명 (한글)
    ingren  = Column(String, nullable=True)   # 성분명 (영문)
    catego  = Column(String, nullable=True)   # 분류
    remark  = Column(String, nullable=True)   # 비고
    effect  = Column(String, nullable=True)   # 효능/효과
    dosage  = Column(String, nullable=True)   # 용법/용량
    precau  = Column(String, nullable=True)   # 주의사항
    guides  = Column(String, nullable=True)   # 안내
    imgurl  = Column(String, nullable=True)   # 이미지 URL
    doping  = Column(String, nullable=True)   # 도핑
    durinf  = Column(String, nullable=True)   # DUR정보
    aspect  = Column(String, nullable=True)   # 성상
    shcate  = Column(String, nullable=True)   # 모양 카테고리
    clcate  = Column(String, nullable=True)   # 색상 카테고리
    dfcate  = Column(String, nullable=True)   # 제형 카테고리
    intact  = Column(String, nullable=True)   # 상호복용