import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

load_dotenv()

SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    # 1. 연결이 살아있는지 쿼리 실행 전 매번 확인 (가장 확실한 방법)
    pool_pre_ping=True,
    # 2. 특정 시간(초)이 지난 연결은 자동으로 폐기하고 새로 생성 (예: 30분)
    pool_recycle=1800,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Base 클래스: 이후 모델들이 상속받을 기본 클래스
Base = declarative_base()

# DB 세션 의존성 함수 (FastAPI에서 사용)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()