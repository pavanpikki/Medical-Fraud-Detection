import os
import re
import cv2
import fitz
import pytesseract
from PIL import Image


def tesseract_available():
    cmd = os.getenv("TESSERACT_CMD")
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    try:
        return pytesseract.get_tesseract_version()
    except Exception:
        return None


def extract_text(path, extension):
    version = tesseract_available()
    if not version:
        return "", "Tesseract OCR is not installed or was not found."

    images = []
    if extension == ".pdf":
        doc = fitz.open(path)
        for page in doc:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            image_path = f"{path}_page_{page.number}.png"
            pix.save(image_path)
            images.append(cv2.imread(image_path))
            os.unlink(image_path)
        doc.close()
    else:
        images.append(cv2.imread(path))

    text_parts = []
    confidence = []
    for image in images:
        if image is None:
            continue
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.fastNlMeansDenoising(gray)
        gray = cv2.resize(gray, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
        threshold = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        data = pytesseract.image_to_data(threshold, output_type=pytesseract.Output.DICT)
        text_parts.extend([token for token in data["text"] if token.strip()])
        confidence.extend([float(value) for value in data["conf"] if str(value).isdigit() or str(value).replace(".", "", 1).isdigit()])
    text = " ".join(text_parts)
    average = sum(confidence) / len(confidence) if confidence else 0
    warning = None if average >= 55 else "Some fields could not be reliably extracted. Please verify the extracted information."
    return text, warning


def extract_fields(text):
    def pattern(*labels):
        return re.compile(r"(?i)\b(?:%s)\b\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9 \.,/$\-]{1,80})" % "|".join(re.escape(label) for label in labels))

    fields = {}
    rules = {
        "Patient Name": ("patient name", "patient"),
        "Patient ID": ("patient id", "beneficiary id", "medicare id"),
        "Provider Name": ("provider name", "hospital"),
        "Provider ID": ("provider id",),
        "Claim Amount": ("claim amount", "amount"),
        "Diagnosis Code": ("diagnosis code", "diagnosis"),
        "Procedure Code": ("procedure code", "procedure"),
        "Admission Date": ("admission date",),
        "Discharge Date": ("discharge date",),
    }
    for target, labels in rules.items():
        match = pattern(*labels).search(text)
        fields[target] = match.group(1).strip().rstrip(" .") if match else ""
    if fields["Admission Date"] and fields["Discharge Date"]:
        fields["Days Admitted"] = ""
    return fields
