import cv2
import numpy as np
import os
from rembg import remove

# --- 설정 구간 ---
INPUT_DIR = "/home/azureuser/backend/rx-for-you-backend/icon_img/icon_org"   # 원본 알약 사진 폴더
OUTPUT_ICON_DIR = "/home/azureuser/backend/rx-for-you-backend/icon_img/icon_new"   # 아이콘 저장 폴더

ICON_SIZE = 150      # 최종 아이콘 가로/세로 크기 (px)
PADDING_RATIO = 0.1  # 알약 주변 여백 비율 (0.1 = 10%)

# 폴더 생성
os.makedirs(OUTPUT_ICON_DIR, exist_ok=True)

def process_rembg(image_path):
    """이미지에서 배경을 제거하고 4채널(RGBA) 이미지를 반환"""
    try:
        with open(image_path, 'rb') as i:
            input_data = i.read()
        output_data = remove(input_data)
        nparr = np.frombuffer(output_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED)
        return img
    except Exception as e:
        print(f"❌ 배경 제거 실패 ({os.path.basename(image_path)}): {e}")
        return None

def create_square_icon(rgba_image, size, padding_ratio):
    """화질 손실 없이 객체를 중앙에 배치하고 아이콘으로 만듦"""
    
    # 1. 알파(투명도) 채널 분리
    alpha = rgba_image[:, :, 3]
    
    # [화질 개선 1] 노이즈 픽셀 무시
    # rembg가 남긴 눈에 보이지 않는 반투명 찌꺼기를 무시하기 위해 임계값 적용
    _, binary_alpha = cv2.threshold(alpha, 10, 255, cv2.THRESH_BINARY)
    coords = cv2.findNonZero(binary_alpha)
    
    if coords is None:
        return None # 유효한 객체가 없음

    # 2. 찌꺼기가 제거된 정확한 영역만 자르기 (Crop)
    x, y, w, h = cv2.boundingRect(coords)
    crop_img = rgba_image[y:y+h, x:x+w]

    # 3. 목표 크기 및 배율 계산
    fit_size = int(size * (1.0 - (padding_ratio * 2)))
    scale = fit_size / max(w, h)
    
    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))

    # [화질 개선 2] 크기 변환 방향에 따른 최적 보간법 선택
    # 축소할 때는 INTER_AREA (픽셀 깨짐 방지), 확대 시에는 INTER_CUBIC
    if scale < 1.0:
        interpolation = cv2.INTER_AREA
    else:
        interpolation = cv2.INTER_CUBIC

    # [화질 개선 3] 검은 테두리(Halo) 방지
    # RGB 채널과 Alpha 채널을 분리해서 리사이즈 후 다시 합침
    bgr = crop_img[:, :, :3]
    a = crop_img[:, :, 3]

    resized_bgr = cv2.resize(bgr, (new_w, new_h), interpolation=interpolation)
    resized_a = cv2.resize(a, (new_w, new_h), interpolation=interpolation)

    # 리사이즈된 채널 다시 결합 (RGBA)
    resized_obj = np.dstack((resized_bgr, resized_a))

    # 4. 완전 투명한 빈 캔버스 생성
    icon_canvas = np.zeros((size, size, 4), dtype=np.uint8)

    # 5. 중앙 정렬 좌표 계산 및 합성
    center_x = (size - new_w) // 2
    center_y = (size - new_h) // 2

    icon_canvas[center_y:center_y+new_h, center_x:center_x+new_w] = resized_obj

    return icon_canvas

# --- 실행 구간 ---
print("🚀 고화질 대표 아이콘 생성을 시작합니다!")

# 알약 파일 목록 로드
pill_files = [f for f in os.listdir(INPUT_DIR) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]

if not pill_files:
    print(f"❌ 원본 폴더가 비어있거나 이미지가 없습니다: {INPUT_DIR}")
    exit()

count = 0
for filename in pill_files:
    pill_path = os.path.join(INPUT_DIR, filename)
    base_name = os.path.splitext(filename)[0]
    
    # 투명도 유지를 위해 반드시 PNG로 저장
    save_path = os.path.join(OUTPUT_ICON_DIR, f"{base_name}_icon.png")

    # 1. 배경 제거
    pill_rgba = process_rembg(pill_path)
    if pill_rgba is None: continue

    # 2. 아이콘화 처리 (노이즈 제거 + 고화질 리사이즈)
    icon_img = create_square_icon(pill_rgba, ICON_SIZE, PADDING_RATIO)
    
    if icon_img is not None:
        # 3. 이미지 저장
        cv2.imwrite(save_path, icon_img)
        print(f"✅ 아이콘 생성 완료: {os.path.basename(save_path)}")
        count += 1
    else:
        print(f"⚠️ 유효한 알약 영역을 찾지 못함: {filename}")

print(f"\n✨ 총 {count}개의 고화질 아이콘이 '{OUTPUT_ICON_DIR}' 폴더에 성공적으로 저장되었습니다!")