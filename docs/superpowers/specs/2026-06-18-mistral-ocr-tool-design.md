# Mistral OCR Tool — Design Spec

**Date:** 2026-06-18
**Status:** Approved

## Overview

A Python desktop GUI application that uses the Mistral OCR API to convert PDFs into well-structured Markdown files with extracted images.

## Architecture

```
main.py (entry point)
 └─ ocr_tool/
     ├── app.py        # CustomTkinter GUI
     ├── ocr_engine.py # Mistral API wrapper
     └── utils.py      # Helpers: encoding, images, paths
```

## GUI Layout

- **Mode selector:** Radio buttons — Folder mode / Single PDF mode
- **Input path:** Text field + Browse button — selects folder or PDF file depending on mode
- **Output path:** Text field + Browse button — target directory
- **Options checkbox:** Include images (saves to images/ subfolder alongside MD)
- **Start button:** Begins processing
- **Progress bar:** Shows overall progress (N of M PDFs)
- **Status log:** Scrollable text area showing per-file results (done/processing/queued/errors)
- **Open Output Folder button:** Appears after completion

## OCR Engine

- Uses official `mistralai` Python SDK
- API call: `client.ocr.process(model="mistral-ocr-latest", document={...}, include_image_base64=True, table_format="markdown")`
- Input: PDF read as bytes, base64-encoded
- Output: merged markdown from all pages into single `.md` file per PDF
- Images saved to `<output>/<pdf_name>_images/` subfolder
- Sequential processing with per-file progress updates

## Dependencies

- `customtkinter` — Modern themed Tkinter GUI
- `mistralai` — Official Mistral Python SDK
- `python-dotenv` — Load API key from .env file

## Behavior

- API key loaded from `.env` → `MISTRAL_API_KEY`
- Missing API key: error shown, Start disabled
- Bad file: logged, skipped, batch continues
- Network errors: one retry, then logged and skipped
- Empty result: warning, skipped
- Per-file progress reflected in status log and progress bar

## Project Files

| File | Purpose |
|------|---------|
| `.env` | API key (user fills in) |
| `requirements.txt` | Python dependencies |
| `main.py` | Entry point, loads env, launches GUI |
| `ocr_tool/__init__.py` | Package init |
| `ocr_tool/app.py` | Full CustomTkinter GUI class |
| `ocr_tool/ocr_engine.py` | MistralOCR class wrapping all API calls |
| `ocr_tool/utils.py` | encode_file(), save_images(), ensure_dir() |
