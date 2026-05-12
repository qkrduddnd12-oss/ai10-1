import cv2
import albumentations as A
import numpy as np
import os
from rembg import remove

print("★★★ 작업을 시작합니다! ★★★")

# 1. 파일 경로 및 생성할 개수 설정
image_path = r"C:\Users\EL034\Desktop\1stPython\data\ty500.png"
output_dir = r"C:\Users\EL034\Desktop\1stPython\data"
output_base_name = "ty500_aug"
num_augmentations = 5  # 증강 이미지 개수

# 2. 배경 지우기
print("-> 배경을 투명하게 지우는 중입니다...")
with open(image_path, 'rb') as file:
    input_data = file.read()

output_data = remove(input_data)
nparr = np.frombuffer(output_data, np.uint8)
image = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED) 
image = cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA)
print("✅ 배경 제거 완료!")

height, width = image.shape[:2]

# 3. 증강 레시피 설정
print(f"-> {num_augmentations}장의 다양한 증강 이미지를 생성합니다...")

transform = A.Compose([
    # 기하학적 변환
    A.HorizontalFlip(p=0.5),
    A.VerticalFlip(p=0.5),
    
    # 회전, 이동, 크기 조절
    A.Affine(
        scale=(0.8, 1.2), 
        translate_percent=(-0.1, 0.1), 
        rotate=(-45, 45), 
        mode=cv2.BORDER_CONSTANT, 
        cval=(0, 0, 0, 0), 
        p=0.8
    ),
    
    # 전단 변환 (비틀기)
    A.Affine(
        shear={"x": (-15, 15), "y": (-15, 15)}, 
        mode=cv2.BORDER_CONSTANT, 
        cval=(0, 0, 0, 0), 
        p=0.3
    ),

    # 원근 변환
    A.Perspective(scale=(0.05, 0.1), p=0.3),

    # 자르기
    A.RandomResizedCrop(size=(height, width), scale=(0.8, 1.0), p=0.3),

    # 가림 효과 (투명 배경)
    A.CoarseDropout(
        max_holes=5, 
        max_height=40, 
        max_width=40, 
        fill_value=(0, 0, 0, 0), 
        p=0.3
    ),

    # 지우기 및 가림
    # A.CoarseDropout(max_holes=3, max_height=40, max_width=40, fill_value=0, p=0.3),
    # A.GridDropout(ratio=0.1, unit_size_min=10, unit_size_max=30, random_offset=True, fill_value=0, p=0.2),
])

# 4. 반복문을 통한 여러 장 생성 및 저장
for i in range(1, num_augmentations + 1):
    # 매 반복마다 transform이 실행되며 새로운 랜덤 요소가 뽑힘
    augmented = transform(image=image)
    aug_img = augmented['image']

    # 다시 컴퓨터가 읽을 수 있는 색상 배열(BGRA)로 변경
    aug_img_bgr = cv2.cvtColor(aug_img, cv2.COLOR_RGBA2BGRA)
    
    # 파일 이름에 번호를 붙여서 저장 (예: ty500_aug_1.png, ty500_aug_2.png ...)
    save_path = os.path.join(output_dir, f"{output_base_name}_{i}.png")
    cv2.imwrite(save_path, aug_img_bgr)
    
    print(f"[{i}/{num_augmentations}] 저장 완료: {save_path}")

print("✅ 모든 증강 작업이 성공적으로 끝났습니다!")