import os
from dotenv import load_dotenv
from msrest.authentication import ApiKeyCredentials
from azure.cognitiveservices.vision.customvision.prediction import CustomVisionPredictionClient

load_dotenv()

PREDICTION_KEY      = os.getenv("PREDICTION_KEY")
PREDICTION_ENDPOINT = os.getenv("PREDICTION_ENDPOINT")
PROJECT_ID          = os.getenv("PROJECT_ID")
PUBLISHED_NAME      = os.getenv("PUBLISHED_NAME", "Iteration1")

def get_predictor() -> CustomVisionPredictionClient:
    credentials = ApiKeyCredentials(in_headers={"Prediction-key": PREDICTION_KEY})
    return CustomVisionPredictionClient(PREDICTION_ENDPOINT, credentials)

def predict_image(image_data: bytes) -> dict:
    predictor = get_predictor()
    results = predictor.classify_image(PROJECT_ID, PUBLISHED_NAME, image_data)

    predictions = [
        {"tag": p.tag_name, "probability": round(p.probability * 100, 2)}
        for p in results.predictions
    ]
    
    predictions.sort(key=lambda x: x["probability"], reverse=True)
    
    if predictions[0]:
        return predictions[0]
    else:
        return None
