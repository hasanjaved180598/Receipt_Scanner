import cv2
import numpy as np
import pytesseract
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def _crop_to_receipt(img: np.ndarray) -> np.ndarray:

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)


    _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return img

    largest = max(contours, key=cv2.contourArea)
    img_area = img.shape[0] * img.shape[1]
    contour_area = cv2.contourArea(largest)


    if contour_area < img_area * 0.15:
        return img

    x, y, w, h = cv2.boundingRect(largest)

    pad = 10
    pad_top = 40
    x = max(x - pad, 0)
    y = max(y - pad_top, 0)
    w = min(w + 2 * pad, img.shape[1] - x)
    h = min(h + pad + pad_top, img.shape[0] - y)

    return img[y:y + h, x:x + w]


def _correct_orientation(gray: np.ndarray) -> np.ndarray:

    try:
        osd = pytesseract.image_to_osd(gray)
        rotation_match = [line for line in osd.split("\n") if "Rotate" in line]
        if rotation_match:
            angle = int(rotation_match[0].split(":")[1].strip())
            if angle == 90:
                gray = cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
            elif angle == 180:
                gray = cv2.rotate(gray, cv2.ROTATE_180)
            elif angle == 270:
                gray = cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE)
    except Exception:

        pass
    return gray


def _enhance_contrast(gray: np.ndarray) -> np.ndarray:
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(gray)


def _deskew(gray: np.ndarray) -> np.ndarray:
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]
    coords = np.column_stack(np.where(thresh > 0))

    if len(coords) < 20:
        return gray

    angle = cv2.minAreaRect(coords)[-1]

    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    if abs(angle) < 0.5:
        return gray

    (h, w) = gray.shape[:2]
    center = (w // 2, h // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        gray, matrix, (w, h),
        flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    img = _crop_to_receipt(img)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = _correct_orientation(gray)
    contrast_enhanced = _enhance_contrast(gray)
    denoised = cv2.fastNlMeansDenoising(contrast_enhanced, h=10)
    deskewed = _deskew(denoised)

    thresh = cv2.adaptiveThreshold(
        deskewed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 15
    )

    return thresh


def extract_text(image_bytes: bytes) -> str:
    processed = preprocess_image(image_bytes)
    pil_image = Image.fromarray(processed)

    config = "--psm 6"
    text = pytesseract.image_to_string(pil_image, config=config)
    return text


if __name__ == "__main__":
    import sys
    with open(sys.argv[1], "rb") as f:
        image_bytes = f.read()
    print(extract_text(image_bytes))