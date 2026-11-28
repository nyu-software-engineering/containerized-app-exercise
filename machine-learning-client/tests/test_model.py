"""tests for ingredient detection"""

import json
from pathlib import Path

import pytest
from PIL import Image, UnidentifiedImageError
from ultralytics import YOLOWorld

import model as model_client


@pytest.fixture(name="groceries")
def load_groceries():
    """read the configured groceries"""
    path = Path(model_client.__file__).with_name("groceries.json")

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def test_loads_grocery_labels(tmp_path, groceries):
    """check the prepared model"""
    output_path = tmp_path / "kitchen-world.pt"
    model_client.prepare_model(output_path)
    prepared_model = YOLOWorld(output_path)

    ingredients = []
    for labels in groceries.values():
        ingredients.extend(labels)

    assert output_path.is_file()
    assert list(prepared_model.names.values()) == ingredients


def test_sorted_labels(groceries):
    """check category and label order"""
    assert list(groceries) == sorted(groceries)

    for labels in groceries.values():
        assert labels == sorted(labels)


def test_unique_labels(groceries):
    """check for duplicate labels"""
    ingredients = []
    for labels in groceries.values():
        ingredients.extend(labels)

    assert len(ingredients) == len(set(ingredients))


def test_food_and_drink_labels(groceries):
    """check common grocery labels"""
    ingredients = []
    for labels in groceries.values():
        ingredients.extend(labels)

    assert {"apple", "beer can", "wine bottle"} <= set(ingredients)


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("0023c920-fruit_145.jpg", {"carrot"}),
        ("015011cc-fruit_109.jpg", {"apple", "carrot", "orange"}),
        ("0202fe83-fruit_62.jpg", {"apple", "orange"}),
        ("05dc044d-fruit_83.jpg", {"apple", "carrot", "orange"}),
    ],
)
def test_detects_ingredients(kitchen_model, image_dir, filename, expected):
    """check predictions against image labels"""
    detections = model_client.detect_ingredients(kitchen_model, image_dir / filename)

    names = []
    for detection in detections:
        names.append(detection["name"])

        assert 0 <= detection["confidence"] <= 1

    assert expected <= set(names)


def test_rejects_invalid_image(tmp_path, kitchen_model):
    """check that invalid images are rejected"""
    image = tmp_path / "invalid.png"
    image.write_text("not an image")

    with pytest.raises(UnidentifiedImageError):
        model_client.detect_ingredients(kitchen_model, image)


def test_blank_image_returns_nothing(tmp_path, kitchen_model):
    """check an empty image"""
    image = tmp_path / "empty.png"
    Image.new("RGB", (128, 128), "black").save(image)

    assert not model_client.detect_ingredients(kitchen_model, image)
