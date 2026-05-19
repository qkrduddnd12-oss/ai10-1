"""
DB의 drug 테이블에서 drugcd를 읽어
약학정보원 상세 페이지에서 성상 / 도핑정보 / DUR정보를 수집하여 엑셀로 저장
"""

import re, time, os, sys
from typing import List, Dict
import requests
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

OUTPUT = "pill_extra_결과.xlsx"

EXCEL_SOURCE = os.path.join(os.path.dirname(__file__), "crawling", "pill_list_최신.xlsx")

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


# ── 엑셀에서 drugcd / drugnm 로드 ───────────────────────────────
def load_drugs_from_db() -> List[Dict]:
    wb = openpyxl.load_workbook(EXCEL_SOURCE)
    ws = wb.active
    result = []
    for row in ws.iter_rows(min_row=3, values_only=True):
        번호, 코드, 약품명, _, _, 카테고리, *_ = row
        if not 코드:
            continue
        result.append({
            "번호":     번호,
            "drug_cd":  str(코드).strip(),
            "약품명":   str(약품명 or "").strip(),
            "카테고리": str(카테고리 or "").strip(),
        })
    return result


# ── 텍스트 정제 ───────────────────────────────────────────────────
def trim(text, limit=1000):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:limit]


# ── requests: 성상 수집 (AJAX JSON 파싱) ─────────────────────────
def scrape_appearance(session, drug_cd):
    import json
    result = {"성상": ""}
    try:
        ajax_url = f"https://health.kr/searchDrug/ajax/ajax_result_drug.asp?drug_cd={drug_cd}"
        resp = session.get(ajax_url, timeout=20)
        data = json.loads(resp.text)
        if data:
            idfylength = data[0].get("idfylength", "")
            parts = idfylength.split("|")
            # idfylength 형식: "장축|단축|두께|성상|각인1|각인2|..."
            if len(parts) >= 4 and parts[3]:
                result["성상"] = parts[3].strip()
    except Exception as e:
        print(f"    [성상 오류 {drug_cd}] {e}")
    return result


# ── Playwright: 도핑정보 / DUR정보 배치 수집 ─────────────────────
def batch_playwright(drug_codes):
    doping_map, dur_map = {}, {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=UA)
        page    = context.new_page()
        page.on("dialog", lambda d: d.accept())

        for i, code in enumerate(drug_codes, 1):
            print(f"    [{i:3d}/{len(drug_codes)}] {code}", end=" ", flush=True)
            try:
                page.goto(
                    f"https://health.kr/searchDrug/result_drug.asp?drug_cd={code}",
                    timeout=30000, wait_until="domcontentloaded",
                )
                page.wait_for_timeout(2000)

                doping_text      = _extract_doping(page)
                doping_map[code] = doping_text

                dur_text      = _extract_dur(page)
                dur_map[code] = dur_text

                status = []
                if doping_text: status.append("도핑O")
                if dur_text:    status.append("DURO")
                print(" ".join(status) if status else "정보없음")

            except Exception as e:
                print(f"오류({e})")
                doping_map[code] = ""
                dur_map[code]    = ""

            time.sleep(0.4)

        browser.close()

    return doping_map, dur_map


def _extract_doping(page):
    try:
        el = page.query_selector("#doping")
        if el:
            text = el.inner_text().strip()
            if text and len(text) > 5:
                return trim(text)
    except Exception:
        pass
    return ""


def _extract_dur(page):
    try:
        for sel in ["#dur_category", "#tr_DUR"]:
            el = page.query_selector(sel)
            if el:
                text = el.inner_text().strip()
                if text and len(text) > 5:
                    return trim(text)
    except Exception:
        pass
    return ""


# ── 엑셀 저장 ─────────────────────────────────────────────────────
def save_excel(rows, path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "추가정보"

    H_FILL   = PatternFill(start_color="2E75B6", end_color="2E75B6", fill_type="solid")
    H_FONT   = Font(name="맑은 고딕", bold=True, color="FFFFFF", size=11)
    H_ALIGN  = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ALT_FILL = PatternFill(start_color="EEF4FB", end_color="EEF4FB", fill_type="solid")
    D_ALIGN  = Alignment(vertical="top", wrap_text=True)
    D_FONT   = Font(name="맑은 고딕", size=10)
    thin = Side(style="thin", color="CCCCCC")
    BDR  = Border(left=thin, right=thin, top=thin, bottom=thin)

    cols = [
        ("번호",     5),
        ("drug_cd", 24),
        ("약품명",  25),
        ("카테고리", 18),
        ("성상",    45),
        ("도핑정보", 55),
        ("DUR정보",  60),
        ("상세URL",  42),
    ]

    for ci, (h, w) in enumerate(cols, 1):
        cell = ws.cell(row=1, column=ci, value=h)
        cell.fill = H_FILL; cell.font = H_FONT
        cell.alignment = H_ALIGN; cell.border = BDR
        ws.column_dimensions[cell.column_letter].width = w
    ws.row_dimensions[1].height = 28

    for ri, d in enumerate(rows, 2):
        code = d.get("drug_cd", "")
        vals = [
            d["번호"],
            code,
            d["약품명"],
            d["카테고리"],
            d.get("성상", ""),
            d.get("도핑정보", ""),
            d.get("DUR정보", ""),
            f"https://health.kr/searchDrug/result_drug.asp?drug_cd={code}" if code else "",
        ]
        for ci, v in enumerate(vals, 1):
            cell = ws.cell(row=ri, column=ci, value=v)
            cell.font = D_FONT; cell.alignment = D_ALIGN; cell.border = BDR
            if ri % 2 == 0:
                cell.fill = ALT_FILL

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)


# ── 메인 ─────────────────────────────────────────────────────────
def main():
    print("=" * 60)
    print(f"소스: PostgreSQL drug 테이블  →  결과: {OUTPUT}")
    print("=" * 60)

    drugs = load_drugs_from_db()
    print(f"총 {len(drugs)}개 약품 로드 완료\n")

    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": "https://health.kr/"})

    results = []

    # 1단계: 성상 수집 (requests)
    print("1단계: 성상 수집")
    for idx, drug in enumerate(drugs, 1):
        code = drug["drug_cd"]
        print(f"  [{idx:3d}/{len(drugs)}] {code}  {drug['약품명']:<28}", end=" ", flush=True)

        info = scrape_appearance(session, code)
        print("완료" if info.get("성상") else "없음")

        results.append({**drug, **info, "도핑정보": "", "DUR정보": ""})
        time.sleep(0.5)

    # 2단계: 도핑정보 / DUR정보 수집 (Playwright)
    all_codes = [r["drug_cd"] for r in results]
    print(f"\n2단계: 도핑정보 / DUR정보 수집 ({len(all_codes)}개, Playwright)")
    doping_map, dur_map = batch_playwright(all_codes)

    for r in results:
        r["도핑정보"] = doping_map.get(r["drug_cd"], "")
        r["DUR정보"]  = dur_map.get(r["drug_cd"], "")

    save_excel(results, OUTPUT)

    appear = sum(1 for r in results if r.get("성상"))
    doping = sum(1 for r in results if r.get("도핑정보"))
    dur    = sum(1 for r in results if r.get("DUR정보"))
    print(f"\n{'=' * 60}")
    print(f"성상:     {appear}/{len(results)}개 수집")
    print(f"도핑정보: {doping}/{len(results)}개 수집")
    print(f"DUR정보:  {dur}/{len(results)}개 수집")
    print(f"저장 완료: {OUTPUT}")
    print("=" * 60)


if __name__ == "__main__":
    main()
