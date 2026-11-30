"""Blink detector: finds a face in a camera frame and says if the eyes are open.

How it works:

1. MediaPipe's face landmarker finds 478 points on the face.
2. Six of those points outline each eye.
3. The eye aspect ratio (EAR) compares each eye's height to its width.
   An open eye gives roughly 0.25 to 0.35, and the ratio falls towards 0
   as the eye closes. It does not change when the face moves closer to or
   further from the camera, because height and width scale together.
4. If the average ratio of both eyes is under the threshold, the eyes are closed.

Every result carries a "reason" that says why a face was or was not found:
"ok", "no_face", "too_dark" or "bad_image". The game can use it to tell
the player what to fix, for example to turn on a light.

The face model is a separate file. Run `python face_model.py` once to get it.

To try the detector on a photo of a face:

    python detector.py photo.jpg
"""

import sys
import threading
from functools import lru_cache
from math import dist

import mediapipe as mp
import numpy as np
from PIL import Image

from face_model import model_path

POINTS_PER_EYE = 6
# Where the six points of each eye sit in MediaPipe's list of face points,
# in the order eye_aspect_ratio() expects:
# corner, upper lid, upper lid, opposite corner, lower lid, lower lid.
RIGHT_EYE = (33, 160, 158, 133, 153, 144)
LEFT_EYE = (362, 385, 387, 263, 373, 380)
# Below this average ratio the eyes count as closed.
CLOSED_EAR_THRESHOLD = 0.2
# Pixels go from 0 (black) to 255 (white). A frame with no face whose
# average is under this is treated as too dark to see a face in.
DARK_BRIGHTNESS = 40

# The values a result's "reason" can take.
REASON_OK = "ok"
REASON_NO_FACE = "no_face"
REASON_TOO_DARK = "too_dark"
REASON_BAD_IMAGE = "bad_image"

# One landmarker is shared by every request, so only one thread may use it at a time.
_DETECT_LOCK = threading.Lock()


def eye_aspect_ratio(eye):
    """Return the eye aspect ratio for one eye.

    eye is a sequence of six (x, y) points in this order:
    corner, upper lid, upper lid, opposite corner, lower lid, lower lid.
    The second point sits above the sixth and the third above the fifth.

    Raises ValueError if eye does not hold six (x, y) points,
    or if the two corners are the same point.
    """
    if len(eye) != POINTS_PER_EYE:
        raise ValueError(f"an eye needs {POINTS_PER_EYE} points, got {len(eye)}")
    for point in eye:
        if len(point) != 2:
            raise ValueError(f"each point must be an (x, y) pair, got {point!r}")

    corner, upper_a, upper_b, far_corner, lower_b, lower_a = eye
    width = dist(corner, far_corner)
    if width == 0:
        raise ValueError("the eye corners are the same point, so it has no width")

    height = dist(upper_a, lower_a) + dist(upper_b, lower_b)
    return height / (2.0 * width)


def average_eye_aspect_ratio(left_eye, right_eye):
    """Return the mean eye aspect ratio of both eyes.

    Averaging the two eyes smooths out noise in a single eye's landmarks.
    """
    return (eye_aspect_ratio(left_eye) + eye_aspect_ratio(right_eye)) / 2.0


@lru_cache(maxsize=1)
def get_landmarker():
    """Load the MediaPipe face landmarker once and reuse it.

    Raises FileNotFoundError if the model file has not been downloaded.
    """
    path = model_path()
    if not path.is_file():
        raise FileNotFoundError(
            f"face model not found at {path}. Run 'python face_model.py' to download it."
        )

    options = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(path)),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        num_faces=1,
    )
    return mp.tasks.vision.FaceLandmarker.create_from_options(options)


def find_face_landmarks(image):
    """Return the face points MediaPipe finds in image, or None if there is no face.

    image is an RGB picture as a numpy array of shape (height, width, 3).
    Each point is an (x, y) pair between 0 and 1, as a fraction of the
    picture's width and height.
    """
    landmarker = get_landmarker()
    frame = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=np.ascontiguousarray(image, dtype=np.uint8),
    )
    with _DETECT_LOCK:
        result = landmarker.detect(frame)

    if not result.face_landmarks:
        return None

    return [(point.x, point.y) for point in result.face_landmarks[0]]


def eye_points(landmarks, indexes, width, height):
    """Return one eye's six points in pixels.

    MediaPipe gives each point as a fraction of the picture's size. The
    eye ratio needs real distances, so a wide picture must not stretch
    the eye sideways. Multiplying by width and height puts both
    directions back on the same scale.
    """
    return [(landmarks[i][0] * width, landmarks[i][1] * height) for i in indexes]


def prepare_image(image):
    """Return image as an RGB picture: whole numbers 0-255, shape (height, width, 3).

    A picture that is already in that form is returned unchanged.
    A grey picture gets three equal colour channels, and the see-through
    layer of an RGBA picture is dropped. Values outside 0-255 are cut off.

    Raises ValueError if image is not a picture: not numbers, empty,
    or the wrong number of dimensions or colour channels.
    """
    pixels = np.asarray(image)
    if pixels.dtype.kind not in "uifb":
        raise ValueError("a picture must be an array of numbers")
    if pixels.size == 0:
        raise ValueError("the picture is empty")

    if pixels.ndim == 2:
        pixels = pixels[:, :, np.newaxis]
    if pixels.ndim != 3:
        raise ValueError(f"a picture has 2 or 3 dimensions, got {pixels.ndim}")

    channels = pixels.shape[2]
    if channels == 1:
        pixels = np.repeat(pixels, 3, axis=2)
    elif channels == 4:
        pixels = pixels[:, :, :3]
    elif channels != 3:
        raise ValueError(f"a picture has 1, 3 or 4 colour channels, got {channels}")

    if pixels.dtype != np.uint8:
        pixels = np.clip(pixels, 0, 255).astype(np.uint8)
    return pixels


def brightness(image):
    """Return the average pixel value of image, from 0 (black) to 255 (white)."""
    return float(np.mean(image))


def is_too_dark(image, limit=DARK_BRIGHTNESS):
    """Return True if image is so dark that a face could not be seen in it."""
    return brightness(image) < limit


def no_face(reason=REASON_NO_FACE):
    """Return the result for a frame where no usable face was found.

    eyes_open stays True so that a frame without a face is never a blink.
    """
    return {"face_found": False, "eyes_open": True, "ear": None, "reason": reason}


def why_no_face(image):
    """Return the reason to give when no face was found in image."""
    return REASON_TOO_DARK if is_too_dark(image) else REASON_NO_FACE


def analyze_eyes(image, find_landmarks=None, threshold=CLOSED_EAR_THRESHOLD):
    """Say whether a face is in the frame and whether its eyes are open.

    image is a picture as a numpy array, normally RGB with shape
    (height, width, 3). Grey and RGBA pictures are converted first.
    find_landmarks replaces the MediaPipe step, which lets tests run without
    the model. threshold is the eye ratio below which the eyes count as closed.

    Returns a dict with:
      face_found  True if a face was found
      eyes_open   False only when a face was found and its eyes are closed
      ear         the average eye aspect ratio, or None if no face was found
      reason      "ok", or why no face was found:
                  "no_face", "too_dark" or "bad_image"

    Anything that is not a picture gives "bad_image" instead of an error,
    so one broken frame cannot stop a game.
    """
    try:
        image = prepare_image(image)
    except ValueError:
        return no_face(REASON_BAD_IMAGE)

    finder = find_landmarks or find_face_landmarks
    landmarks = finder(image)
    if not landmarks or len(landmarks) <= max(LEFT_EYE + RIGHT_EYE):
        return no_face(why_no_face(image))

    height, width = image.shape[:2]
    left_eye = eye_points(landmarks, LEFT_EYE, width, height)
    right_eye = eye_points(landmarks, RIGHT_EYE, width, height)

    try:
        ear = average_eye_aspect_ratio(left_eye, right_eye)
    except ValueError:
        return no_face()

    return {
        "face_found": True,
        "eyes_open": ear >= threshold,
        "ear": round(ear, 4),
        "reason": REASON_OK,
    }


def load_photo(path):
    """Return the photo at path as an RGB array, or None if it cannot be opened."""
    try:
        with Image.open(path) as photo:
            return np.asarray(photo.convert("RGB"))
    except OSError:
        return None


def main(argv=None):
    """Print what the detector sees in each photo named on the command line.

    Returns 0 if every photo was read, 1 if any could not be opened,
    or 2 if no photo was named.
    """
    paths = sys.argv[1:] if argv is None else argv
    if not paths:
        print("usage: python detector.py photo.jpg [more photos]")
        return 2

    exit_code = 0
    for path in paths:
        image = load_photo(path)
        if image is None:
            print(f"{path}: could not open this file as a picture")
            exit_code = 1
            continue
        print(f"{path}: {analyze_eyes(image)}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
