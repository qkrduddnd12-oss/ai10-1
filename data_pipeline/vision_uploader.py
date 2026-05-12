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
TRAINING_KEY      = "9op1hof3MrAQKpiuJXkYiy19KBU0f19oxWkOZmFTq8TW8w9YVo70JQQJ99CEACYeBjFXJ3w3AAAJACOGop5N"
TRAINING_ENDPOINT = "https://rx4ucv.cognitiveservices.azure.com/"
PROJECT_ID        = "1team-rx4u-cls"

SOURCE_EXCEL = ""
IMAGE_DIR    = "/home/azureuser/drug_img"
BATCH_SIZE   = 64  # Custom Vision 단일 배치 최대 이미지 수

IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".gif")
