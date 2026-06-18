# Mistral OCR GUI Tool — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a CustomTkinter desktop app that converts PDFs to Markdown via Mistral OCR API.

**Architecture:** 4 files — entry point (`main.py`), GUI (`app.py`), API wrapper (`ocr_engine.py`), helpers (`utils.py`). The GUI calls the engine, the engine calls Mistral's SDK.

**Tech Stack:** Python 3.10+, CustomTkinter, mistralai SDK, python-dotenv

## Global Constraints

- API key from `.env` file via `MISTRAL_API_KEY`
- Tables output as markdown format
- Images saved to `<output>/<pdf_name>_images/` subfolder
- One merged `.md` file per PDF input
- Both folder-mode (batch) and single-file-mode supported
- GUI defaults: dark theme, folder mode selected, images enabled

---

### Task 1: Project Scaffold & Dependencies

**Files:**
- Create: `requirements.txt`
- Create: `.env`
- Create: `ocr_tool/__init__.py`

**Interfaces:**
- Produces: `requirements.txt` with pinned deps, `.env` template, package init

- [ ] **Step 1: Create requirements.txt**

```
customtkinter>=5.2.0
mistralai>=1.0.0
python-dotenv>=1.0.0
```

- [ ] **Step 2: Create .env template**

```
MISTRAL_API_KEY=your_key_here
```

- [ ] **Step 3: Create package init**

```python
# ocr_tool/__init__.py
```

- [ ] **Step 4: Install dependencies**

Run: `pip install -r requirements.txt`

---

### Task 2: Utility Helpers

**Files:**
- Create: `ocr_tool/utils.py`

**Interfaces:**
- Produces: `encode_file_to_base64(file_path: str) -> str`, `save_images_from_page(page: object, output_dir: str) -> list[str]`, `ensure_dir(path: str) -> None`

- [ ] **Step: Write utils.py**

```python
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
```

---

### Task 3: OCR Engine

**Files:**
- Create: `ocr_tool/ocr_engine.py`

**Interfaces:**
- Consumes: `utils.encode_file_to_base64`, `utils.save_images_from_page`, `utils.get_image_dir_for_pdf`, `utils.ensure_dir`
- Produces: `MistralOCREngine` class — `__init__(api_key: str)`, `process_pdf(pdf_path: str, output_dir: str, include_images: bool, progress_callback: callable | None) -> dict`

- [ ] **Step: Write ocr_engine.py**

```python
"""Mistral OCR API wrapper — handles PDF → Markdown conversion."""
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
        progress_callback: callable | None = None,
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
            return {"success": False, "output_md": None, "pages": 0, "error": str(e), "images_saved": 0}

        pages = getattr(response, "pages", []) or []
        total_pages = len(pages)

        if total_pages == 0:
            return {"success": False, "output_md": None, "pages": 0, "error": "No pages returned", "images_saved": 0}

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

            # Replace image placeholders with relative paths
            if img_dir:
                img_rel = os.path.basename(img_dir)
                page_md = _fix_image_refs(page_md, img_rel, page)

                # Actually save images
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
    import re

    images = getattr(page, "images", []) or []
    for img in images:
        img_id = getattr(img, "id", None)
        if not img_id:
            continue
        ext = "png"
        if "." in img_id:
            base, ext = img_id.rsplit(".", 1)
        filename = img_id if "." in img_id else f"{img_id}.{ext}"
        local_ref = f"{img_rel_dir}/{filename}"
        # Replace `![img-id](img-id)` with `![img-id](images_folder/img-id.png)`
        markdown = markdown.replace(f"]({img_id})", f"]({local_ref})")
    return markdown


import os
```

---

### Task 4: GUI Application

**Files:**
- Create: `ocr_tool/app.py`

**Interfaces:**
- Consumes: `MistralOCREngine`
- Produces: `OCRApp(CustomTkinter.CTk)` — the main application window

- [ ] **Step: Write app.py**

```python
"""CustomTkinter GUI for the Mistral OCR Tool."""
import os
import threading
import tkinter.filedialog as fd

import customtkinter as ctk

from ocr_tool.ocr_engine import MistralOCREngine

# Theme setup
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class OCRApp(ctk.CTk):
    def __init__(self, engine: MistralOCREngine):
        super().__init__()

        self.engine = engine
        self.title("Mistral OCR Tool")
        self.geometry("700x580")
        self.resizable(True, True)
        self.minsize(600, 480)

        # State
        self.input_path = ctk.StringVar()
        self.output_path = ctk.StringVar()
        self.mode_var = ctk.StringVar(value="folder")
        self.include_images_var = ctk.BooleanVar(value=True)
        self.is_processing = False

        self._build_ui()

    # ── UI Construction ──────────────────────────────────────────

    def _build_ui(self):
        # Title
        self.title_label = ctk.CTkLabel(
            self, text="🧠 Mistral OCR Tool",
            font=ctk.CTkFont(size=22, weight="bold")
        )
        self.title_label.pack(pady=(20, 5))

        self.subtitle = ctk.CTkLabel(
            self, text="Convert PDFs to Markdown using Mistral OCR",
            font=ctk.CTkFont(size=13)
        )
        self.subtitle.pack(pady=(0, 15))

        # Mode toggle
        mode_frame = ctk.CTkFrame(self)
        mode_frame.pack(pady=(5, 10), fill="x", padx=30)
        ctk.CTkLabel(mode_frame, text="Mode:", font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", padx=(10, 10))
        ctk.CTkRadioButton(
            mode_frame, text="Folder", variable=self.mode_var, value="folder",
            command=self._on_mode_change
        ).pack(side="left", padx=10)
        ctk.CTkRadioButton(
            mode_frame, text="Single PDF", variable=self.mode_var, value="file",
            command=self._on_mode_change
        ).pack(side="left", padx=10)

        # Input path
        input_frame = ctk.CTkFrame(self)
        input_frame.pack(pady=(5, 5), fill="x", padx=30)
        ctk.CTkLabel(input_frame, text="📁 Input:", width=80, anchor="w").pack(side="left", padx=(10, 5))
        self.input_entry = ctk.CTkEntry(input_frame, textvariable=self.input_path, placeholder_text="Select a folder...")
        self.input_entry.pack(side="left", fill="x", expand=True, padx=5, pady=8)
        self.browse_input_btn = ctk.CTkButton(
            input_frame, text="Browse...", width=80, command=self._browse_input
        )
        self.browse_input_btn.pack(side="right", padx=(5, 10), pady=8)

        # Output path
        output_frame = ctk.CTkFrame(self)
        output_frame.pack(pady=(5, 5), fill="x", padx=30)
        ctk.CTkLabel(output_frame, text="📂 Output:", width=80, anchor="w").pack(side="left", padx=(10, 5))
        self.output_entry = ctk.CTkEntry(output_frame, textvariable=self.output_path, placeholder_text="Select output folder...")
        self.output_entry.pack(side="left", fill="x", expand=True, padx=5, pady=8)
        self.browse_output_btn = ctk.CTkButton(
            output_frame, text="Browse...", width=80, command=self._browse_output
        )
        self.browse_output_btn.pack(side="right", padx=(5, 10), pady=8)

        # Options
        options_frame = ctk.CTkFrame(self)
        options_frame.pack(pady=(10, 5), fill="x", padx=30)
        ctk.CTkLabel(options_frame, text="Options", font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", padx=10, pady=(8, 0))
        ctk.CTkCheckBox(
            options_frame, text="Include images (saved to images/ subfolder)",
            variable=self.include_images_var
        ).pack(anchor="w", padx=20, pady=(5, 8))

        # Start button
        self.start_btn = ctk.CTkButton(
            self, text="▶ START OCR", font=ctk.CTkFont(size=15, weight="bold"),
            height=44, command=self._start_ocr
        )
        self.start_btn.pack(pady=(10, 5), padx=30, fill="x")

        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(self)
        self.progress_bar.pack(pady=(5, 5), padx=30, fill="x")
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=11))
        self.progress_label.pack()

        # Status log
        self.log_box = ctk.CTkTextbox(self, height=160, font=ctk.CTkFont(size=11))
        self.log_box.pack(pady=(5, 5), padx=30, fill="both", expand=True)

        # Open output button (hidden until done)
        self.open_btn = ctk.CTkButton(
            self, text="📂 Open Output Folder", command=self._open_output,
            state="disabled"
        )
        self.open_btn.pack(pady=(0, 10))

    # ── Event handlers ───────────────────────────────────────────

    def _on_mode_change(self):
        mode = self.mode_var.get()
        placeholder = "Select a folder..." if mode == "folder" else "Select a PDF file..."
        self.input_entry.configure(placeholder_text=placeholder)
        self.input_path.set("")

    def _browse_input(self):
        if self.mode_var.get() == "folder":
            path = fd.askdirectory(title="Select Input Folder")
        else:
            path = fd.askopenfilename(
                title="Select PDF File",
                filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
            )
        if path:
            self.input_path.set(path)

    def _browse_output(self):
        path = fd.askdirectory(title="Select Output Folder")
        if path:
            self.output_path.set(path)

    def _open_output(self):
        out = self.output_path.get()
        if out and os.path.isdir(out):
            os.startfile(out)

    # ── Processing ───────────────────────────────────────────────

    def _start_ocr(self):
        if self.is_processing:
            return

        in_path = self.input_path.get().strip()
        out_dir = self.output_path.get().strip()

        if not in_path:
            self._log("❌ Please select an input folder or PDF file.", "error")
            return
        if not out_dir:
            self._log("❌ Please select an output folder.", "error")
            return

        # Gather PDFs
        if self.mode_var.get() == "folder":
            if not os.path.isdir(in_path):
                self._log("❌ Input path is not a valid folder.", "error")
                return
            pdf_files = sorted(
                os.path.join(in_path, f) for f in os.listdir(in_path)
                if f.lower().endswith(".pdf")
            )
            if not pdf_files:
                self._log("⚠ No PDF files found in the selected folder.", "warn")
                return
        else:
            if not os.path.isfile(in_path):
                self._log("❌ Selected file does not exist.", "error")
                return
            pdf_files = [in_path]

        self._log(f"📄 Found {len(pdf_files)} PDF(s) to process.\n", "info")

        self.is_processing = True
        self.start_btn.configure(state="disabled", text="⏳ Processing...")
        self.open_btn.configure(state="disabled")

        # Run in background thread to keep UI responsive
        thread = threading.Thread(
            target=self._run_ocr, args=(pdf_files, out_dir), daemon=True
        )
        thread.start()

    def _run_ocr(self, pdf_files: list[str], out_dir: str):
        include_images = self.include_images_var.get()
        total = len(pdf_files)
        results = []

        for idx, pdf_path in enumerate(pdf_files):
            pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
            self._log(f"⏳ {pdf_name} — processing...", "info")

            def on_page(current, total_pages):
                self.after(0, lambda: self._log(
                    f"   page {current}/{total_pages}...", "info"
                ))

            result = self.engine.process_pdf(
                pdf_path, out_dir, include_images=include_images,
                progress_callback=on_page
            )
            results.append((pdf_name, result))

            if result["success"]:
                img_info = f" ({result['images_saved']} images)" if result["images_saved"] > 0 else ""
                self.after(0, lambda n=pdf_name, r=result, i=img_info: self._log(
                    f"✅ {n} → done — {r['pages']} pages{i}", "success"
                ))
            else:
                self.after(0, lambda n=pdf_name, r=result: self._log(
                    f"❌ {n} → failed: {r['error']}", "error"
                ))

            # Update progress
            self.after(0, lambda c=idx + 1, t=total: self._update_progress(c, t))

        # Done
        success_count = sum(1 for _, r in results if r["success"])
        fail_count = total - success_count
        self.after(0, lambda: self._on_done(success_count, fail_count, total))

    def _on_done(self, success: int, failed: int, total: int):
        self.is_processing = False
        self.start_btn.configure(state="normal", text="▶ START OCR")
        self._log(f"\n🎉 Done! {success}/{total} succeeded, {failed} failed.", "info")
        if success > 0:
            self.open_btn.configure(state="normal")

    def _update_progress(self, current: int, total: int):
        self.progress_bar.set(current / total)
        self.progress_label.configure(text=f"{current} of {total} PDFs")

    def _log(self, msg: str, level: str = "info"):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
```

---

### Task 5: Entry Point

**Files:**
- Create: `main.py`

**Interfaces:**
- Consumes: `OCRApp`, `MistralOCREngine`
- Produces: Runnable application entry point

- [ ] **Step: Write main.py**

```python
"""Entry point for the Mistral OCR GUI tool."""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("MISTRAL_API_KEY")
if not api_key:
    print("ERROR: MISTRAL_API_KEY not found in .env file.")
    print("Please add your Mistral API key to the .env file:")
    print("  MISTRAL_API_KEY=your_key_here")
    sys.exit(1)

from ocr_tool.app import OCRApp
from ocr_tool.ocr_engine import MistralOCREngine

engine = MistralOCREngine(api_key=api_key)
app = OCRApp(engine)
app.mainloop()
```

---

### Task 6: Install & Smoke Test

- [ ] **Step 1: Install dependencies**

Run: `pip install -r requirements.txt`

- [ ] **Step 2: Update .env with real API key**

Edit `.env` and replace `your_key_here` with the actual Mistral API key.

- [ ] **Step 3: Launch the app**

Run: `python main.py`

Expected: GUI window opens with dark theme, title "Mistral OCR Tool", mode selector, input/output fields, Start button.

- [ ] **Step 4: Test with a real PDF**

Select a PDF, set output folder, click Start. Verify:
- `.md` file created in output folder with correct content
- Images subfolder created (if images enabled)
- Status log shows progress and results
