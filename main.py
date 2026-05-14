from drug.router import router as drug_router
from drug.database import Base, engine
from fastapi import FastAPI, UploadFile, File

Base.metadata.create_all(bind=engine)
app = FastAPI()

app.include_router(drug_router) # /drugs

# 경로 설정 (URL)
@app.get("/")
def read_root():
    return {"message": "ai 10기 1팀 벡엔드 서버입니다."}

@app.post("/recognize")
async def recognize_image(image: UploadFile = File(...)):
    # 1. 기본적인 정보 확인 (로그)
    print(f"파일명: {image.filename}")
    print(f"콘텐츠 타입: {image.content_type}")

    # 2. 파일을 서버에 직접 저장해서 확인하기
    UPLOAD_DIR = "/home/azureuser/test_img"
    import os
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

    file_path = os.path.join(UPLOAD_DIR, image.filename)
    with open(file_path, "wb") as f:
        f.write(await image.read()) # 바이너리 내용을 읽어서 파일로 저장
    
    return {"message": "이미지 수신 완료", "path": file_path}