"""
DB 약품명 전체로 e약은요 API 호출 → intrcQesitm 출력
서버에서 실행: python data_pipeline/check_intrc.py
"""
import os
import re
import time
import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

SERVICE_KEY  = os.getenv("EDRUG_SERVICE_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")
BASE_URL     = "http://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList"

# mg 단위 텍스트만 제거 (숫자는 유지)
_MG_PATTERN = re.compile(r'(밀리그람|밀리그램|밀리리터|mg|mL|ml)', re.IGNORECASE)

def normalize_name(drugnm: str) -> str:
    return _MG_PATTERN.sub('', drugnm).strip()


def get_all_drugs(engine):
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT drugcd, drugnm FROM drug ORDER BY drugcd")).fetchall()
    return rows


def fetch_intrc(item_name: str) -> str | None:
    try:
        resp = requests.get(
            BASE_URL,
            params={
                "serviceKey": SERVICE_KEY,
                "pageNo":     1,
                "numOfRows":  1,
                "type":       "json",
                "itemName":   item_name,
            },
            timeout=10,
        )
        resp.raise_for_status()
        items = resp.json().get("body", {}).get("items") or []
        if items:
            return items[0].get("intrcQesitm")
        return None
    except Exception as e:
        return f"[ERROR] {e}"


def main():
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    drugs  = get_all_drugs(engine)

    total   = len(drugs)
    found   = 0
    missing = 0

    log_dir  = os.path.join(os.path.dirname(__file__), "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, f"intrc_{time.strftime('%Y%m%d_%H%M%S')}.log")

    def log(msg: str):
        print(msg)
        f.write(msg + "\n")

    with open(log_path, "w", encoding="utf-8") as f:
        log(f"총 {total}개 약품 조회 시작")
        log("=" * 60)

        for i, (drugcd, drugnm) in enumerate(drugs, 1):
            search_name = normalize_name(drugnm)
            intrc = fetch_intrc(search_name)

            if intrc is None:
                missing += 1
                status = "없음"
            elif intrc.startswith("[ERROR]"):
                status = intrc
            else:
                found += 1
                status = "있음"

            log(f"[{i:>4}/{total}] {drugnm}")
            log(f"         검색명  : {search_name}")
            log(f"         상태    : {status}")
            if intrc and not intrc.startswith("[ERROR]"):
                log(f"         intrcQesitm: {intrc.strip()}")
            log("")

            time.sleep(0.2)

        log("=" * 60)
        log(f"완료 | 전체: {total} | 상호작용 있음: {found} | 없음: {missing}")

    print(f"\n로그 저장 완료: {log_path}")


if __name__ == "__main__":
    main()
