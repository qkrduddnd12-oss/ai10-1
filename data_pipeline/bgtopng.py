from PIL import Image
import os

# 입력 폴더
INPUT_DIR = "/home/azureuser/bg_img"

# 출력 폴더
OUTPUT_DIR = "/home/azureuser/bg_img_png"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# 처리할 확장자
extensions = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

for filename in os.listdir(INPUT_DIR):
    print(filename)
    if filename.lower().endswith(extensions):

        input_path = os.path.join(INPUT_DIR, filename)

        # 파일명만 추출
        base_name = os.path.splitext(filename)[0]

        output_path = os.path.join(
            OUTPUT_DIR,
            f"{base_name}.png"
        )

        try:
            with Image.open(input_path) as img:

                # PNG 저장용 변환
                img = img.convert("RGBA")

                # PNG 압축 저장
                img.save(
                    output_path,
                    format="PNG",
                    optimize=True,
                    compress_level=6   # 0~9 추천은 6
                )

                print(f"변환 완료: {filename}")

        except Exception as e:
            print(f"에러: {filename} / {e}")

print("전체 완료")