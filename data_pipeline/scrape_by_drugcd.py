"""
pill_list_최신.xlsx 의 '코드' 컬럼(drug_cd)으로
약학정보원 상세 페이지에서 의약품 정보를 수집하여 새 엑셀로 저장
"""

import re, time
import requests
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

SOURCE  = "pill_list_최신2.xlsx"
OUTPUT  = "pill_info_결과2.xlsx"

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


# ── 소스 엑셀 읽기 ───────────────────────────────────────────────
def load_source(path):
    wb = openpyxl.load_workbook(path)
    ws = wb.worksheets[0]

    # 헤더 찾기 (None이 아닌 첫 행)
    header_row = 1
    for r in range(1, ws.max_row + 1):
        vals = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
        if any(v is not None for v in vals):
            header_row = r
            headers = vals
            break

    # 코드 컬럼 인덱스 찾기
    code_col = next((i for i, h in enumerate(headers) if h and "코드" in str(h)), 1)

    drugs = []
    for row in ws.iter_rows(min_row=header_row + 1, values_only=True):
        if not row or row[0] is None:
            continue
        code = str(row[code_col]).strip() if row[code_col] else ""
        if not code:
            continue
        drugs.append({
            "번호":     row[0],
            "drug_cd":  code,
            "약품명":   str(row[2]).strip() if len(row) > 2 and row[2] else "",
            "성분_한글": str(row[3]).strip() if len(row) > 3 and row[3] else "",
            "성분_영어": str(row[4]).strip() if len(row) > 4 and row[4] else "",
            "카테고리":  str(row[5]).strip() if len(row) > 5 and row[5] else "",
            "비고":      str(row[6]).strip() if len(row) > 6 and row[6] else "",
        })
    return drugs


# ── requests: drug_cd → 효능/용법/주의사항 ──────────────────────
def scrape_text_info(session, drug_cd):
    info = {"효능효과": "", "용법용량": "", "사용상의주의사항": ""}
    try:
        url  = f"https://health.kr/searchDrug/result_drug.asp?drug_cd={drug_cd}"
        resp = session.get(url, timeout=30)
        soup = BeautifulSoup(resp.text, "lxml")

        if any("의약품정보가 없습니다" in (s.string or "")
               for s in soup.find_all("script")):
            return info

        di02 = soup.find(id="druginfo02")
        if di02:
            info.update(parse_sections(di02.get_text(separator="\n", strip=True)))

    except Exception as e:
        print(f"    [오류 {drug_cd}] {e}")

    return info


def parse_sections(text):
    result = {"효능효과": "", "용법용량": "", "사용상의주의사항": ""}
    MAP = {
        "효능 · 효과":      "효능효과",
        "효능·효과":        "효능효과",
        "용법 · 용량":      "용법용량",
        "용법·용량":        "용법용량",
        "사용상의 주의사항": "사용상의주의사항",
        "사용상의주의사항":  "사용상의주의사항",
    }
    SKIP = {
        "전 체", "복사", "허가정보 ∙ 복약정보", "허가정보∙복약정보",
        "효능 · 효과", "효능·효과", "용법 · 용량", "용법·용량",
        "사용상의 주의사항", "사용상의주의사항", "복약정보", "제조/수입사",
    }
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    cur, buf = None, []

    def flush():
        if cur and buf:
            result[cur] = trim("\n".join(buf))

    for line in lines:
        if line in SKIP:
            if line in MAP:
                flush(); buf = []; cur = MAP[line]
            continue
        if cur:
            buf.append(line)

    flush()
    return result


def trim(text):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:500]


# ── requests: drug_cd → 성분(한글/영어) ─────────────────────────
def parse_sunb(sunb_html):
    text = re.sub(r"<[^>]+>", "", sunb_html)
    parts = [p.strip(" |") for p in re.split(r"@", text) if p.strip(" |")]
    kor_list, eng_list = [], []
    for part in parts:
        if "　" not in part:  # U+3000 없으면 성분 항목이 아닌 부가 설명 → 스킵
            continue
        tokens = part.split("　")  # U+3000 ideographic space
        eng_list.append(tokens[0].strip())
        kor_list.append(tokens[1].strip() if len(tokens) >= 2 else "")
    return " / ".join(kor_list), " / ".join(eng_list)


def scrape_ingredients(session, drug_cd):
    kor, eng = "", ""
    try:
        url = f"https://health.kr/searchDrug/ajax/ajax_result_drug2.asp?drug_cd={drug_cd}"
        resp = session.get(url, timeout=20)
        data = resp.json()
        if isinstance(data, list) and data:
            data = data[0]
        sunb = data.get("sunb", "") if isinstance(data, dict) else ""
        if sunb:
            kor, eng = parse_sunb(sunb)
    except Exception as e:
        print(f"    [성분 오류 {drug_cd}] {e}")
    return kor, eng


# ── Playwright: #mediguide 복약정보 배치 수집 ────────────────────
def batch_mediguide(drug_codes):
    results = {}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=UA)
        page    = context.new_page()
        page.on("dialog", lambda d: d.accept())

        for i, code in enumerate(drug_codes, 1):
            print(f"    복약정보 [{i:2d}/{len(drug_codes)}] {code}", end=" ", flush=True)
            try:
                page.goto(
                    f"https://health.kr/searchDrug/result_drug.asp?drug_cd={code}",
                    timeout=25000, wait_until="networkidle",
                )
                page.wait_for_timeout(1500)
                el   = page.query_selector("#mediguide")
                text = el.inner_text().strip() if el else ""
                results[code] = text[:500]
                print("완료" if text else "없음")
            except Exception:
                print("오류")
                results[code] = ""
            time.sleep(0.3)

        browser.close()

    return results


# ── 엑셀 저장 ─────────────────────────────────────────────────────
def save_excel(rows, path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "의약품정보"

    H_FILL   = PatternFill(start_color="2E75B6", end_color="2E75B6", fill_type="solid")
    H_FONT   = Font(name="맑은 고딕", bold=True, color="FFFFFF", size=11)
    H_ALIGN  = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ALT_FILL = PatternFill(start_color="EEF4FB", end_color="EEF4FB", fill_type="solid")
    D_ALIGN  = Alignment(vertical="top", wrap_text=True)
    D_FONT   = Font(name="맑은 고딕", size=10)
    thin = Side(style="thin", color="CCCCCC")
    BDR  = Border(left=thin, right=thin, top=thin, bottom=thin)

    cols = [
        ("번호",           5),
        ("drug_cd",       24),
        ("약품명",         25),
        ("성분(한글)",     20),
        ("성분(영어)",     25),
        ("카테고리",       14),
        ("비고",           18),
        ("효능효과",       55),
        ("용법용량",       55),
        ("사용상의주의사항", 60),
        ("복약정보",       45),
        ("상세URL",        42),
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
            d["성분_한글"],
            d["성분_영어"],
            d["카테고리"],
            d["비고"],
            d.get("효능효과", ""),
            d.get("용법용량", ""),
            d.get("사용상의주의사항", ""),
            d.get("복약정보", ""),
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


# ── 메인 ────────────────────────────────────────────────────────
def main():
    print("=" * 60)
    print(f"소스: {SOURCE}  →  결과: {OUTPUT}")
    print("=" * 60)

    drugs = load_source(SOURCE)
    print(f"총 {len(drugs)}개 약품 로드 완료\n")

    session = requests.Session()
    session.headers.update({"User-Agent": UA, "Referer": "https://health.kr/"})

    results = []

    # 1단계: drug_cd → 효능/용법/주의사항
    print("1단계: 효능효과 / 용법용량 / 사용상의주의사항 수집")
    for idx, drug in enumerate(drugs, 1):
        code = drug["drug_cd"]
        print(f"  [{idx:3d}/{len(drugs)}] {code}  {drug['약품명']:<28}", end=" ", flush=True)

        info = scrape_text_info(session, code)
        has  = any(info.get(k) for k in ["효능효과", "용법용량", "사용상의주의사항"])
        print("완료" if has else "정보없음")

        results.append({**drug, **info, "복약정보": ""})
        time.sleep(0.5)

    # 2단계: Playwright → 복약정보
    codes_to_fetch = [r["drug_cd"] for r in results if r.get("효능효과")]
    print(f"\n2단계: 복약정보 수집 ({len(codes_to_fetch)}개, Playwright)")
    medi_map = batch_mediguide(codes_to_fetch)
    for r in results:
        r["복약정보"] = medi_map.get(r["drug_cd"], "")

    # 3단계: 성분(한글/영어) 비어있거나 개수 불일치인 항목 채우기
    def kor_eng_mismatch(r):
        kor = r.get("성분_한글", "")
        eng = r.get("성분_영어", "")
        if not kor or not eng:
            return True
        # '/' 구분자 기준 성분 개수 비교
        return len(kor.split("/")) != len(eng.split("/"))

    missing = [r for r in results if kor_eng_mismatch(r)]
    print(f"\n3단계: 성분 정보 수집 ({len(missing)}개)")
    for r in missing:
        code = r["drug_cd"]
        print(f"  {code}  {r['약품명']:<28}", end=" ", flush=True)
        kor, eng = scrape_ingredients(session, code)
        if kor or eng:
            r["성분_한글"] = kor
            r["성분_영어"] = eng
        print(f"한글={bool(r['성분_한글'])} 영어={bool(r['성분_영어'])}")
        time.sleep(0.3)

    save_excel(results, OUTPUT)

    ok  = sum(1 for r in results if r.get("효능효과"))
    med = sum(1 for r in results if r.get("복약정보"))
    print(f"\n{'=' * 60}")
    print(f"효능/용법/주의사항: {ok}/{len(results)}개 수집")
    print(f"복약정보:          {med}/{len(results)}개 수집")
    print(f"저장 완료: {OUTPUT}")
    print("=" * 60)


if __name__ == "__main__":
    main()
