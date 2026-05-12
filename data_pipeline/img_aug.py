import cv2
import albumentations as A
import numpy as np
import os
from rembg import remove

print("★★★ 작업을 시작합니다! ★★★")

# 1. VMware 파일 경로 및 생성할 개수 설정
input_dir = "/home/azureuser/drug_img"
output_dir = "/home/azureuser/drug_aug"
num_augmentations = 5  # 증강 이미지 개수

# 저장할 폴더가 없으면 새로 생성합니다.
if not os.path.exists(output_dir):
    os.makedirs(output_dir)
    print(f"-> 폴더 생성 완료: {output_dir}")

# 처리할 이미지 확장자 필터링
valid_extensions = ('.png', '.jpg', '.jpeg', '.bmp')
image_files = [f for f in os.listdir(input_dir) if f.lower().endswith(valid_extensions)]

if not image_files:
    print(f"경고: {input_dir} 경로에 이미지 파일이 없습니다.")
else:
    print(f"총 {len(image_files)}개의 이미지를 발견했습니다. 변환을 시작합니다.\n")

# 2. 폴더 내 모든 이미지 파일 순회
for filename in image_files:
    image_path = os.path.join(input_dir, filename)
    output_base_name = os.path.splitext(filename)[0]  # 확장자를 제외한 파일명 추출
    
    print(f"--- [{filename}] 처리 중 ---")
    
    # 배경 지우기
    print("-> 배경을 투명하게 지우는 중입니다...")
    with open(image_path, 'rb') as file:
        input_data = file.read()

    output_data = remove(input_data)
    nparr = np.frombuffer(output_data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_UNCHANGED) 
    image = cv2.cvtColor(image, cv2.COLOR_BGRA2RGBA)
    print("✅ 배경 제거 완료!")

    height, width = image.shape[:2]

    # 3. 증강 레시피 설정 (각 이미지의 크기에 맞게 동적으로 설정하기 위해 반복문 내부에 배치)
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
        # A.CoarseDropout(
        #     max_holes=5, 
        #     max_height=40, 
        #     max_width=40, 
        #     fill_value=(0, 0, 0, 0), 
        #     p=0.3
        # ),

        # 지우기 및 가림
        # A.CoarseDropout(max_holes=3, max_height=40, max_width=40, fill_value=0, p=0.3),
        # A.GridDropout(ratio=0.1, unit_size_min=10, unit_size_max=30, random_offset=True, fill_value=0, p=0.2),
    ])

    # 4. 반복문을 통한 여러 장 생성 및 저장
    print(f"-> {num_augmentations}장의 다양한 증강 이미지를 생성합니다...")
    for i in range(1, num_augmentations + 1):
        # 매 반복마다 transform이 실행되며 새로운 랜덤 요소가 뽑힘
        augmented = transform(image=image)
        aug_img = augmented['image']

        # 다시 컴퓨터가 읽을 수 있는 색상 배열(BGRA)로 변경
        aug_img_bgr = cv2.cvtColor(aug_img, cv2.COLOR_RGBA2BGRA)
        
        # 파일 이름에 원본 파일명과 번호를 붙여서 저장 (예: ty500_aug_1.png)
        save_path = os.path.join(output_dir, f"{output_base_name}_aug_{i}.png")
        cv2.imwrite(save_path, aug_img_bgr)
        
        print(f"[{i}/{num_augmentations}] 저장 완료: {save_path}")

print("\n✅ 모든 이미지의 증강 작업이 성공적으로 끝났습니다!")