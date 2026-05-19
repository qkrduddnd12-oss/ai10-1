import os
import shutil
import pandas as pd

# 경로 설정
src_dir = '/home/azureuser/ex_img_0515'        # 원본 폴더
dest_dir = '/home/azureuser/ex_img_0515_c'     # 변경된 파일이 들어갈 폴더
excel_path = '/home/azureuser/backend/rx-for-you-backend/data_pipeline/crawling/pill_list_최신.xlsx'

# 1. 결과 저장용 폴더가 없으면 생성
if not os.path.exists(dest_dir):
    os.makedirs(dest_dir)
    print(f"[알림] 폴더 생성 완료: {dest_dir}")

try:
    # [수정됨] header=1 옵션을 주어 엑셀의 2번째 줄(Row 2)을 제목으로 인식하게 합니다. (0부터 시작하므로 1이 두번째 줄)
    df = pd.read_excel(excel_path, engine='openpyxl', header=1)
    
    # [추가됨] 혹시 엑셀 제목에 공백이 들어간 경우를 대비해 컬럼명의 띄어쓰기를 모두 제거합니다.
    df.columns = df.columns.str.strip()
    
    all_files = os.listdir(src_dir)
    
    success_count = 0
    fail_count = 0

    for index, row in df.iterrows():
        # 데이터가 없는 빈 줄은 건너뛰기
        if pd.isna(row.get('약품명')) or pd.isna(row.get('코드')):
            continue
            
        drug_name = str(row['약품명']).strip()
        code = str(row['코드']).strip()
        
        # 엑셀 약품명 내 슬래시(/)를 언더바(_)로 변경
        drug_name_safe = drug_name.replace('/', '_')
        
        matching_files = []
        
        for file in all_files:
            file_name_without_ext, ext = os.path.splitext(file)
            
            if ext.lower() not in ['.png', '.jpg', '.jpeg']:
                continue
            
            if file_name_without_ext == drug_name_safe or file_name_without_ext.startswith(f"{drug_name_safe}_"):
                suffix = file_name_without_ext[len(drug_name_safe):]
                new_file_name = f"{code}{suffix}{ext}"
                matching_files.append((file, new_file_name))
        
        if matching_files:
            for old_name, new_name in matching_files:
                src_path = os.path.join(src_dir, old_name)
                dest_path = os.path.join(dest_dir, new_name)
                
                shutil.copy2(src_path, dest_path)
                print(f"[복사 완료] {old_name}  ->  {new_name}")
                success_count += 1
        else:
            fail_count += 1

    print("-" * 50)
    print(f"작업 완료!")
    print(f"- 성공: {success_count}개 파일 복사됨")
    print("-" * 50)

except Exception as e:
    print(f"오류가 발생했습니다: {e}")