import os
import glob
import openpyxl

from msrest.authentication import ApiKeyCredentials
from azure.cognitiveservices.vision.customvision.training import CustomVisionTrainingClient
from azure.cognitiveservices.vision.customvision.training.models import (
    ImageFileCreateBatch,
    ImageFileCreateEntry,
)

# ── 설정 ────────────────────────────────────────────────────────────
TRAINING_KEY      = os.environ.get("AZURE_CV_TRAINING_KEY", "")
TRAINING_ENDPOINT = os.environ.get("AZURE_CV_ENDPOINT", "")
PROJECT_ID        = os.environ.get("AZURE_CV_PROJECT_ID", "")

SOURCE_EXCEL = "pill_list_최신3.xlsx"
IMAGE_DIR    = "drug_img"
BATCH_SIZE   = 64  # Custom Vision 단일 배치 최대 이미지 수

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".gif")
