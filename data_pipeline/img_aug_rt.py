import cv2
import albumentations as A
import numpy as np
import os
import random
from rembg import remove

# --- 설정 구간 ---
INPUT_DIR = "/home/azureuser/org_img/drug_img"      # 원본 알약 사진 폴더
BG_DIR = "/home/azureuser/bg_img"               # 배경 이미지 폴더
OUTPUT_DIR = "/home/azureuser/bg_aug_img/kpic"     # 최종 저장 폴더
NUM_AUG = 25                                    # 원본 1장당 생성할 합성 이미지 수

# 폴더 생성
os.makedirs(OUTPUT_DIR, exist_ok=True)

def process_rembg(image_path):
    """이미지에서 배경을 제거하고 4채널(RGBA) 이미지를 반환"""
    with open(image_path, 'rb') as i:
        input_data = i.read()
    output_data = remove(input_data)
    nparr = np.frombuffer(output_data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)
    return img

def overlay_pill(background, pill):
    """배경 위에 알약을 원본에 가까운 크기로 랜덤 위치에 합성"""
    bg_h, bg_w = background.shape[:2]
    pill_h, pill_w = pill.shape[:2]
    
  # --- [설정] 알약 크기 범위 ---
    # 배경의 짧은 축 대비 알약의 긴 쪽이 차지할 비율 (0.3 ~ 0.6 추천)
    min_scale_ratio = 0.5  
    max_scale_ratio = 1.0  
    
    # 1. 기준 축 설정 (배경의 짧은 축 vs 알약의 긴 축)
    bg_short_side = min(bg_w, bg_h)
    pill_long_side = max(pill_w, pill_h)
    
    # 2. 랜덤 비율 결정 및 스케일 계산
    rand_ratio = random.uniform(min_scale_ratio, max_scale_ratio)
    # 알약의 긴 면이 배경 짧은 면의 rand_ratio만큼 되도록 스케일링 값 계산
    scale = (bg_short_side * rand_ratio) / pill_long_side

    target_w, target_h = int(pill_w * scale), int(pill_h * scale)
    pill = cv2.resize(pill, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)

    ph, pw = pill.shape[:2]

    # 2. 랜덤 좌표 생성 (합성 위치)
    x = random.randint(0, bg_w - pw)
    y = random.randint(0, bg_h - ph)

    # 3. 알파 채널 분리 및 합성
    alpha_pill = pill[:, :, 3] / 255.0
    alpha_bg = 1.0 - alpha_pill

    for c in range(3):
        background[y:y+ph, x:x+pw, c] = (
            alpha_pill * pill[:, :, c] + alpha_bg * background[y:y+ph, x:x+pw, c]
        )
    return background

# --- 실행 구간 ---
print("🚀 작업을 시작합니다!")

# 배경 및 알약 파일 목록 로드
bg_files = [os.path.join(BG_DIR, f) for f in os.listdir(BG_DIR) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
pill_files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

if not bg_files:
    print("❌ 배경 이미지 폴더가 비어있습니다. 배경 사진을 추가해주세요.")
    exit()

for filename in pill_files:
    print(f"📦 처리 중: {filename}")
    pill_path = os.path.join(INPUT_DIR, filename)
    
    # 1. 실시간 배경 제거
    pill_rgba = process_rembg(pill_path)
    if pill_rgba is None: continue

    # 증강 레시피 수정: 0도 ~ 10도 미세 회전만 적용
    transform = A.Compose([
        A.Rotate(
            limit=(0, 10),      # 0도에서 10도 사이로만 회전
            p=1.0,              # 모든 이미지에 100% 확률로 적용
            border_mode=cv2.BORDER_REPLICATE, 
        ),
        A.HorizontalFlip(p=0.5), # 50% 확률로 좌우 반전
        A.VerticalFlip(p=0.5),   # 50% 확률로 상하 반전
    ])

    base_name = os.path.splitext(filename)[0]

    for i in range(1, NUM_AUG + 1):
        # 3. 알약 자체 변형 적용
        # Albumentations는 RGB를 기대하므로 변환 후 적용
        temp_img = cv2.cvtColor(pill_rgba, cv2.COLOR_BGRA2RGBA)
        augmented = transform(image=temp_img)['image']
        pill_aug = cv2.cvtColor(augmented, cv2.COLOR_RGBA2BGRA)

        # 4. 랜덤 배경 로드 및 합성
        bg_path = random.choice(bg_files)
        bg_img = cv2.imread(bg_path)
        if bg_img is None: continue

        combined = overlay_pill(bg_img.copy(), pill_aug)

        # 5. 결과 저장 (.jpg로 저장하여 용량 최적화)
        save_path = os.path.join(OUTPUT_DIR, f"{base_name}_synth_{i}.jpg")
        cv2.imwrite(save_path, combined)
        print(f"   ∟ [{i}/{NUM_AUG}] 합성 완료")

print("\n✅ 모든 작업이 성공적으로 끝났습니다!")