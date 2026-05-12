from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# DB 접속 주소 형식: postgresql://사용자:비밀번호@호스트:포트/DB이름
SQLALCHEMY_DATABASE_URL = "postgresql://postgres:1st@40.82.152.255:5432/postgres"

engine = create_engine(SQLALCHEMY_DATABASE_URL)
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