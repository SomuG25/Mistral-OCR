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
            self, text="Mistral OCR Tool",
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
        ctk.CTkLabel(
            mode_frame, text="Mode:", font=ctk.CTkFont(size=13, weight="bold")
        ).pack(side="left", padx=(10, 10))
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
        ctk.CTkLabel(
            input_frame, text="Input:", width=80, anchor="w"
        ).pack(side="left", padx=(10, 5))
        self.input_entry = ctk.CTkEntry(
            input_frame, textvariable=self.input_path,
            placeholder_text="Select a folder..."
        )
        self.input_entry.pack(side="left", fill="x", expand=True, padx=5, pady=8)
        self.browse_input_btn = ctk.CTkButton(
            input_frame, text="Browse...", width=80, command=self._browse_input
        )
        self.browse_input_btn.pack(side="right", padx=(5, 10), pady=8)

        # Output path
        output_frame = ctk.CTkFrame(self)
        output_frame.pack(pady=(5, 5), fill="x", padx=30)
        ctk.CTkLabel(
            output_frame, text="Output:", width=80, anchor="w"
        ).pack(side="left", padx=(10, 5))
        self.output_entry = ctk.CTkEntry(
            output_frame, textvariable=self.output_path,
            placeholder_text="Select output folder..."
        )
        self.output_entry.pack(side="left", fill="x", expand=True, padx=5, pady=8)
        self.browse_output_btn = ctk.CTkButton(
            output_frame, text="Browse...", width=80, command=self._browse_output
        )
        self.browse_output_btn.pack(side="right", padx=(5, 10), pady=8)

        # Options
        options_frame = ctk.CTkFrame(self)
        options_frame.pack(pady=(10, 5), fill="x", padx=30)
        ctk.CTkLabel(
            options_frame, text="Options",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(anchor="w", padx=10, pady=(8, 0))
        ctk.CTkCheckBox(
            options_frame, text="Include images (saved to images/ subfolder)",
            variable=self.include_images_var
        ).pack(anchor="w", padx=20, pady=(5, 8))

        # Start button
        self.start_btn = ctk.CTkButton(
            self, text="Start OCR", font=ctk.CTkFont(size=15, weight="bold"),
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
            self, text="Open Output Folder", command=self._open_output,
            state="disabled"
        )
        self.open_btn.pack(pady=(0, 10))

    # ── Event handlers ───────────────────────────────────────────

    def _on_mode_change(self):
        mode = self.mode_var.get()
        placeholder = (
            "Select a folder..." if mode == "folder" else "Select a PDF file..."
        )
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
            self._log("Please select an input folder or PDF file.", "error")
            return
        if not out_dir:
            self._log("Please select an output folder.", "error")
            return

        # Gather PDFs
        if self.mode_var.get() == "folder":
            if not os.path.isdir(in_path):
                self._log("Input path is not a valid folder.", "error")
                return
            pdf_files = sorted(
                os.path.join(in_path, f)
                for f in os.listdir(in_path)
                if f.lower().endswith(".pdf")
            )
            if not pdf_files:
                self._log("No PDF files found in the selected folder.", "warn")
                return
        else:
            if not os.path.isfile(in_path):
                self._log("Selected file does not exist.", "error")
                return
            pdf_files = [in_path]

        self._log(f"Found {len(pdf_files)} PDF(s) to process.\n", "info")

        self.is_processing = True
        self.start_btn.configure(state="disabled", text="Processing...")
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
            self._log(f"{pdf_name} — processing...", "info")

            def on_page(current, total_pages):
                self.after(0, lambda c=current, t=total_pages: self._log(
                    f"   page {c}/{t}...", "info"
                ))

            result = self.engine.process_pdf(
                pdf_path, out_dir,
                include_images=include_images,
                progress_callback=on_page,
            )
            results.append((pdf_name, result))

            if result["success"]:
                img_info = ""
                if result["images_saved"] > 0:
                    img_info = f" ({result['images_saved']} images)"
                self.after(0, lambda n=pdf_name, r=result, i=img_info: self._log(
                    f"{n} — done {r['pages']} pages{i}", "success"
                ))
            else:
                self.after(0, lambda n=pdf_name, r=result: self._log(
                    f"{n} — failed: {r['error']}", "error"
                ))

            # Update progress
            self.after(0, lambda c=idx + 1, t=total: self._update_progress(c, t))

        # Done
        success_count = sum(1 for _, r in results if r["success"])
        failed_count = total - success_count
        self.after(0, lambda: self._on_done(success_count, failed_count, total))

    def _on_done(self, success: int, failed: int, total: int):
        self.is_processing = False
        self.start_btn.configure(state="normal", text="Start OCR")
        self._log(f"\nDone! {success}/{total} succeeded, {failed} failed.", "info")
        if success > 0:
            self.open_btn.configure(state="normal")

    def _update_progress(self, current: int, total: int):
        self.progress_bar.set(current / total)
        self.progress_label.configure(text=f"{current} of {total} PDFs")

    def _log(self, msg: str, level: str = "info"):
        prefixes = {"error": "[ERR] ", "warn": "[WRN] ", "success": "[OK]  "}
        prefix = prefixes.get(level, "")
        self.log_box.insert("end", prefix + msg + "\n")
        self.log_box.see("end")
