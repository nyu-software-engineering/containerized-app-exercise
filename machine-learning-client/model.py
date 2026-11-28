"""detect kitchen ingredients with yolo world"""

import json
from pathlib import Path

from PIL import Image
from ultralytics import YOLOWorld


def prepare_model(output_path="kitchen-world.pt"):
    """download yolo and configure ingredient labels"""
    grocery_file = Path(__file__).with_name("groceries.json")

    with grocery_file.open(encoding="utf-8") as file:
        categories = json.load(file)

    ingredients = []

    for labels in categories.values():
        ingredients.extend(labels)

    model = YOLOWorld("yolov8s-worldv2.pt")
    model.set_classes(ingredients)
    model.save(output_path)


def load_model():
    """load the configured model"""
    return YOLOWorld("kitchen-world.pt")


def detect_ingredients(model, image_file):
    """return detected labels and confidence scores"""
    with Image.open(image_file) as image:
        results = model.predict(image.convert("RGB"), verbose=False)

    detections = []

    for result in results:
        for box in result.boxes:
            label = result.names[int(box.cls.item())]
            confidence = float(box.conf.item())

            detections.append({"name": label, "confidence": confidence})

    return detections
