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
