"""Mistral OCR API wrapper — handles PDF to Markdown conversion."""
from __future__ import annotations

import os
from collections.abc import Callable

from mistralai import Mistral

from ocr_tool.utils import (
    encode_file_to_base64,
    ensure_dir,
    get_image_dir_for_pdf,
    save_images_from_page,
)


class MistralOCREngine:
    """Wraps the Mistral OCR API for PDF-to-Markdown conversion."""

    def __init__(self, api_key: str):
        self.client = Mistral(api_key=api_key)

    def process_pdf(
        self,
        pdf_path: str,
        output_dir: str,
        include_images: bool = True,
        progress_callback: Callable | None = None,
    ) -> dict:
        """Convert a single PDF to Markdown, saving results to output_dir.

        Args:
            pdf_path: Path to the PDF file.
            output_dir: Directory to write .md and images into.
            include_images: Whether to request and save embedded images.
            progress_callback: Optional callable(page_num, total_pages) for progress.

        Returns:
            dict with keys: success (bool), output_md (str|None),
                pages (int), error (str|None), images_saved (int)
        """
        pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]

        try:
            base64_data = encode_file_to_base64(pdf_path)

            response = self.client.ocr.process(
                model="mistral-ocr-latest",
                document={
                    "type": "document_url",
                    "document_url": base64_data,
                },
                table_format="markdown",
                include_image_base64=True if include_images else False,
            )
        except Exception as e:
            return {
                "success": False,
                "output_md": None,
                "pages": 0,
                "error": str(e),
                "images_saved": 0,
            }

        pages = getattr(response, "pages", []) or []
        total_pages = len(pages)

        if total_pages == 0:
            return {
                "success": False,
                "output_md": None,
                "pages": 0,
                "error": "No pages returned from OCR",
                "images_saved": 0,
            }

        # Set up image directory
        total_images = 0
        img_dir = None
        if include_images:
            img_dir = get_image_dir_for_pdf(output_dir, pdf_name)
            ensure_dir(img_dir)

        # Build markdown from all pages
        md_parts = []
        for i, page in enumerate(pages):
            if progress_callback:
                progress_callback(i + 1, total_pages)

            page_md = getattr(page, "markdown", "") or ""

            # Rewrite image references to point at local images folder
            if img_dir:
                img_rel = os.path.basename(img_dir)
                page_md = _fix_image_refs(page_md, img_rel, page)

                # Save extracted images
                saved = save_images_from_page(page, img_dir)
                total_images += len(saved)

            md_parts.append(page_md)

        final_markdown = "\n\n".join(md_parts)
        output_path = os.path.join(output_dir, f"{pdf_name}.md")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(final_markdown)

        return {
            "success": True,
            "output_md": output_path,
            "pages": total_pages,
            "error": None,
            "images_saved": total_images,
        }


def _fix_image_refs(markdown: str, img_rel_dir: str, page: object) -> str:
    """Rewrite image markdown references to point at the local images folder."""
    images = getattr(page, "images", []) or []
    for img in images:
        img_id = getattr(img, "id", None)
        if not img_id:
            continue
        ext = "png"
        if "." in img_id:
            img_id_parts = img_id.rsplit(".", 1)
            ext = img_id_parts[1] if len(img_id_parts) > 1 else "png"
        filename = img_id if "." in img_id else f"{img_id}.{ext}"
        local_ref = f"{img_rel_dir}/{filename}"
        # Replace `![img-id](img-id)` with `![img-id](images_folder/img-id.ext)`
        markdown = markdown.replace(f"]({img_id})", f"]({local_ref})")
    return markdown
