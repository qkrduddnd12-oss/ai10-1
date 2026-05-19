import os
import sys
import re
import glob

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import create_engine
from drug.database import SessionLocal
from drug.models import Drug
from msrest.authentication import ApiKeyCredentials
from azure.cognitiveservices.vision.customvision.training import CustomVisionTrainingClient
from azure.cognitiveservices.vision.customvision.training.models import (
    ImageFileCreateBatch,
    ImageFileCreateEntry,
)

# ── 설정 ────────────────────────────────────────────────────────────
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

TRAINING_KEY      = os.getenv("TRAINING_KEY")
TRAINING_ENDPOINT = os.getenv("TRAINING_ENDPOINT")
PROJECT_ID        = os.getenv("TRAINING_PROJECT_ID")

IMAGE_DIR    = "/home/azureuser/ex_aug_img_0515"
BATCH_SIZE   = 64  # Custom Vision 단일 배치 최대 이미지 수

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".gif")


# ── DB에서 drugcd → drugnm 매핑 로드 ───────────────────────────────
def load_drug_map_from_db() -> dict[str, str]:
    db = SessionLocal()
    try:
        rows = (
            db.query(Drug.drugcd, Drug.drugnm)
            .filter(Drug.drugcd.isnot(None), Drug.drugnm.isnot(None))
            .all()
        )
        return {row.drugcd.strip(): row.drugnm.strip() for row in rows if row.drugcd and row.drugnm}
    finally:
        db.close()


# ── 로컬 이미지 파일 수집 ────────────────────────────────────────────
_SYNTH_RE = re.compile(r'(_cov)?(_\d+)?_synth_\d+$')

def collect_images(image_dir: str, drug_map: dict[str, str]) -> dict[str, tuple[str, str]]:
    """drug_cd 파일명으로 이미지를 찾아 {stem: (약품명, 파일경로)} 반환
    - 원본: A11A0740B0009.jpg
    - 증강: A11A0740B0009_synth_25.jpg
    """
    entries: dict[str, tuple[str, str]] = {}
    for ext in IMAGE_EXTS:
        for path in glob.glob(os.path.join(image_dir, f"*{ext}")):
            stem = os.path.splitext(os.path.basename(path))[0]
            if stem in drug_map:
                entries[stem] = (drug_map[stem], path)
            else:
                base_cd = _SYNTH_RE.sub("", stem)
                if base_cd in drug_map:
                    entries[stem] = (drug_map[base_cd], path)
    return entries


# ── Custom Vision 태그 생성/조회 ─────────────────────────────────────
def get_or_create_tags(trainer: CustomVisionTrainingClient, project_id: str, tag_names: set[str]) -> dict[str, object]:
    existing = {t.name: t for t in trainer.get_tags(project_id)}
    tags: dict[str, object] = {}
    for name in sorted(tag_names):
        if name in existing:
            tags[name] = existing[name]
        else:
            tags[name] = trainer.create_tag(project_id, name)
            print(f"  태그 생성: {name}")
    return tags


# ── 배치 업로드 ──────────────────────────────────────────────────────
def upload_images(
    trainer: CustomVisionTrainingClient,
    project_id: str,
    entries: dict[str, tuple[str, str]],
    tag_map: dict[str, object],
) -> tuple[int, int]:
    items = list(entries.items())
    total = len(items)
    success = 0

    for start in range(0, total, BATCH_SIZE):
        batch_items = items[start : start + BATCH_SIZE]
        image_entries = []

        for drug_cd, (drug_name, path) in batch_items:
            tag = tag_map.get(drug_name)
            if tag is None:
                print(f"  [경고] 태그 없음: {drug_name} ({drug_cd})")
                continue
            with open(path, "rb") as f:
                data = f.read()
            image_entries.append(
                ImageFileCreateEntry(
                    name=os.path.basename(path),
                    contents=data,
                    tag_ids=[tag.id],
                )
            )

        if not image_entries:
            continue

        result = trainer.create_images_from_files(
            project_id, ImageFileCreateBatch(images=image_entries)
        )

        if result.is_batch_successful:
            success += len(image_entries)
            end = min(start + BATCH_SIZE, total)
            print(f"  배치 [{start + 1}~{end}] 완료 ({len(image_entries)}개)")
        else:
            ok = sum(1 for img in result.images if img.status == "OK")
            success += ok
            for img in result.images:
                if img.status != "OK":
                    print(f"  [실패] {img.source_url}: {img.status}")
            end = min(start + BATCH_SIZE, total)
            print(f"  배치 [{start + 1}~{end}] 부분 완료 ({ok}/{len(image_entries)})")

    return success, total


# ── 메인 ─────────────────────────────────────────────────────────────
def main():

    print("=" * 60)
    print("Azure Custom Vision 이미지 업로드")
    print("=" * 60)

    print(f"\n1. 약품 목록 로드: drug 테이블 (PostgreSQL)")
    drug_map = load_drug_map_from_db()
    print(f"   {len(drug_map)}개 약품 로드 완료")

    print(f"\n2. 이미지 수집: {IMAGE_DIR}/")
    if not os.path.isdir(IMAGE_DIR):
        print(f"   [오류] '{IMAGE_DIR}' 폴더가 없습니다.")
        return
    entries = collect_images(IMAGE_DIR, drug_map)
    unmatched = len(drug_map) - len(entries)
    print(f"   매칭된 이미지: {len(entries)}개  (미매칭: {unmatched}개)")

    if not entries:
        print("   업로드할 이미지가 없습니다.")
        return

    print("\n3. Azure Custom Vision 연결 중...")
    credentials = ApiKeyCredentials(in_headers={"Training-key": TRAINING_KEY})
    trainer = CustomVisionTrainingClient(TRAINING_ENDPOINT, credentials)
    project = trainer.get_project(PROJECT_ID)
    print(f"   프로젝트: {project.name}")

    print("\n4. 태그 준비 중...")
    tag_names = {name for name, _ in entries.values()}
    tag_map = get_or_create_tags(trainer, PROJECT_ID, tag_names)
    print(f"   태그 {len(tag_map)}개 준비 완료")

    print(f"\n5. 이미지 업로드 (배치 크기: {BATCH_SIZE})")
    success, total = upload_images(trainer, PROJECT_ID, entries, tag_map)

    print(f"\n{'=' * 60}")
    print(f"업로드 완료: {success}/{total}개 성공")
    print("=" * 60)

if __name__ == "__main__":
    main()
