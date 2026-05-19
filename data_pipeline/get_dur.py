"""
DB 약품명 전체로 e약은요 → DUR API 순서로 상호작용 정보(intrcQesitm) 조회 후 출력
서버에서 실행: python data_pipeline/fetch_intrc.py
"""
import os
import re
import time
import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

load_dotenv()

SERVICE_KEY  = os.getenv("EDRUG_SERVICE_KEY")
DATABASE_URL = os.getenv("DATABASE_URL")

EDRUG_URL = "http://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList"
DUR_URL   = "http://apis.data.go.kr/1471000/DURPrdlstInfoService03/getUsjntTabooInfoList03"

# mg 단위 텍스트만 제거 (숫자는 유지)
_UNIT_PATTERN = re.compile(r'(밀리그람|밀리그램|밀리리터|μg|mg|mL|ml)', re.IGNORECASE)

def normalize_name(drugnm: str) -> str:
    return _UNIT_PATTERN.sub('', drugnm).strip()


def get_all_drugs(engine):
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT drugcd, drugnm FROM drug ORDER BY drugcd")).fetchall()
    return rows


def fetch_edrug_intrc(item_name: str) -> str | None:
    try:
        resp = requests.get(EDRUG_URL, params={
            "serviceKey": SERVICE_KEY,
            "pageNo": 1, "numOfRows": 1,
            "type": "json", "itemName": item_name,
        }, timeout=10)
        resp.raise_for_status()
        items = resp.json().get("body", {}).get("items") or []
        return items[0].get("intrcQesitm") if items else None
    except Exception as e:
        return f"[ERROR] {e}"


def fetch_dur_intrc(item_name: str) -> str | None:
    try:
        resp = requests.get(DUR_URL, params={
            "serviceKey": SERVICE_KEY,
            "pageNo": 1, "numOfRows": 100,
            "type": "json", "itemName": item_name,
        }, timeout=10)
        resp.raise_for_status()
        items = resp.json().get("body", {}).get("items") or []
        if not items:
            return None
        seen = {}
        for item in items:
            ingr    = item.get("MIXTURE_INGR_KOR_NAME", "").strip()
            content = item.get("PROHBT_CONTENT", "").strip()
            if ingr and ingr not in seen:
                seen[ingr] = content
        lines = [f"{ingr}: {content}" if content else ingr for ingr, content in seen.items()]
        return "\n".join(lines) if lines else None
    except Exception as e:
        return f"[ERROR] {e}"


def save_excel(rows: list[dict], excel_path: str):
    wb = Workbook()
    ws = wb.active
    ws.title = "상호작용정보"

    headers = ["약품코드", "약품명", "검색명", "출처", "상호작용(intrcQesitm)"]
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill      = header_fill
        cell.font      = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    found_fill   = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    missing_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")

    for row_idx, row in enumerate(rows, 2):
        fill   = found_fill if row["intrc"] else missing_fill
        values = [row["drugcd"], row["drugnm"], row["search_name"], row["source"], row["intrc"] or ""]
        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col, value=val)
            cell.fill      = fill
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    ws.column_dimensions["A"].width = 15
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 25
    ws.column_dimensions["D"].width = 10
    ws.column_dimensions["E"].width = 80

    wb.save(excel_path)


def main():
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    drugs  = get_all_drugs(engine)

    total   = len(drugs)
    found   = 0
    missing = 0
    results = []

    log_dir    = os.path.join(os.path.dirname(__file__), "logs")
    os.makedirs(log_dir, exist_ok=True)
    timestamp  = time.strftime('%Y%m%d_%H%M%S')
    log_path   = os.path.join(log_dir, f"intrc_{timestamp}.log")
    excel_path = os.path.join(log_dir, f"intrc_{timestamp}.xlsx")

    def log(msg: str):
        print(msg)
        f.write(msg + "\n")

    with open(log_path, "w", encoding="utf-8") as f:
        log(f"총 {total}개 약품 조회 시작")
        log("=" * 60)

        for i, (drugcd, drugnm) in enumerate(drugs, 1):
            search_name = normalize_name(drugnm)

            # e약은요 먼저, 없으면 DUR 폴백
            intrc  = fetch_edrug_intrc(search_name)
            source = "e약은요"
            if not intrc or intrc.startswith("[ERROR]"):
                dur_intrc = fetch_dur_intrc(search_name)
                if dur_intrc and not dur_intrc.startswith("[ERROR]"):
                    intrc  = dur_intrc
                    source = "DUR"

            if not intrc or intrc == "" or intrc.startswith("[ERROR]"):
                missing += 1
                status = "없음"
                source = "-"
                intrc  = None
            else:
                found += 1
                status = f"있음 ({source})"

            results.append({
                "drugcd":      drugcd,
                "drugnm":      drugnm,
                "search_name": search_name,
                "source":      source,
                "intrc":       intrc,
            })

            log(f"[{i:>4}/{total}] {drugnm}")
            log(f"         검색명  : {search_name}")
            log(f"         상태    : {status}")
            if intrc:
                log(f"         intrcQesitm: {intrc.strip()}")
            log("")

            time.sleep(0.2)

        log("=" * 60)
        log(f"완료 | 전체: {total} | 상호작용 있음: {found} | 없음: {missing}")

    save_excel(results, excel_path)
    print(f"\n로그 저장 완료 : {log_path}")
    print(f"엑셀 저장 완료 : {excel_path}")


if __name__ == "__main__":
    main()
