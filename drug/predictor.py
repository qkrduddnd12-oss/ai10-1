from msrest.authentication import ApiKeyCredentials
from azure.cognitiveservices.vision.customvision.prediction import CustomVisionPredictionClient

PREDICTION_KEY      = "PCSwTmoLAbkAitjVPDqVECAlWGxzyAIfMxWlME7fgaezxDvJ5qwEJQQJ99CEACYeBjFXJ3w3AAAIACOGbfb7"
PREDICTION_ENDPOINT = "https://rx4ucv-prediction.cognitiveservices.azure.com/"
PROJECT_ID          = "78820a1e-5506-4ec4-8b69-65ee74b8f89c"
PUBLISHED_NAME      = "Iteration1"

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
