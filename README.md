# Mistral OCR Tool

A desktop GUI application that converts PDFs to well-structured Markdown files using the [Mistral OCR API](https://docs.mistral.ai/studio-api/document-processing/basic_ocr).

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-5B9BD5.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Features

- 🖥️ **Clean Dark-themed GUI** built with CustomTkinter
- 📁 **Folder mode** — batch process all PDFs in a folder
- 📄 **Single-file mode** — process one PDF at a time
- 🖼️ **Image extraction** — extracts embedded images and saves them locally
- 📝 **Markdown output** — preserves document structure (headings, lists, tables)
- 📊 **Live progress** — per-file and per-page status updates
- 🧵 **Threaded processing** — UI stays responsive during OCR

## Requirements

- Python 3.10+
- A [Mistral API key](https://console.mistral.ai/api-keys)

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/SomuG25/Mistral-OCR.git
cd Mistral-OCR

# 2. Install dependencies
pip install -r requirements.txt

# 3. Add your Mistral API key to .env
echo "MISTRAL_API_KEY=your_api_key_here" > .env

# 4. Launch the app
python main.py
```

## Usage

1. **Choose mode:** Select **Folder** (batch) or **Single PDF**
2. **Select input:** Browse to a folder of PDFs or a single PDF file
3. **Select output:** Choose where `.md` files and images will be saved
4. **Images (optional):** Toggle the checkbox to extract and save embedded images
5. **Click "Start OCR"** and watch the progress

### Output structure

```
output/
├── document_1.md
├── document_1_images/
│   ├── img-0.jpeg
│   └── img-1.png
├── document_2.md
└── document_2_images/
    └── img-0.jpeg
```

Each `.md` file contains the full document text with preserved formatting. Image placeholders in the markdown reference the local `_images/` subfolder.

## Configuration

| Option | Location | Description |
|--------|----------|-------------|
| API Key | `.env` → `MISTRAL_API_KEY` | Your Mistral API key |
| Theme | `app.py` line 12 | `set_appearance_mode("dark")` — change to `"light"` if preferred |

## Tech Stack

- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) — Modern desktop GUI
- [Mistral AI Python SDK](https://github.com/mistralai/client-python) — Official OCR API client
- [python-dotenv](https://github.com/theskumar/python-dotenv) — Environment variable management

## License

MIT
