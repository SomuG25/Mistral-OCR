"""Utility helpers for file encoding, image saving, and directory management."""
import base64
import os
import re


def encode_file_to_base64(file_path: str) -> str:
    """Read a file and return its base64-encoded string with data URI prefix."""
    with open(file_path, "rb") as f:
        raw = base64.b64encode(f.read()).decode("utf-8")
    return f"data:application/pdf;base64,{raw}"


def ensure_dir(path: str) -> None:
    """Create directory if it doesn't exist."""
    os.makedirs(path, exist_ok=True)


def save_images_from_page(page: object, output_dir: str) -> list[str]:
    """Extract and save images from an OCR page response.

    Args:
        page: A page object from mistralai SDK OCR response (has `.images` list).
        output_dir: Directory to save images into.

    Returns:
        List of saved image filenames (for logging).
    """
    saved = []
    images = getattr(page, "images", []) or []
    for img in images:
        img_id = getattr(img, "id", None)
        img_b64 = getattr(img, "image_base64", None)
        if not img_id or not img_b64:
            continue

        # Parse the base64 data URI
        match = re.match(r"data:image/(\w+);base64,(.*)", img_b64)
        if not match:
            # Try without URI prefix
            raw_b64 = img_b64
            ext = "png"
        else:
            ext = match.group(1)
            raw_b64 = match.group(2)

        filename = img_id if "." in img_id else f"{img_id}.{ext}"
        filepath = os.path.join(output_dir, filename)
        with open(filepath, "wb") as f:
            f.write(base64.b64decode(raw_b64))
        saved.append(filename)
    return saved


def get_image_dir_for_pdf(output_dir: str, pdf_name: str) -> str:
    """Return the image subdirectory path for a given PDF."""
    return os.path.join(output_dir, f"{pdf_name}_images")
