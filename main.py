import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
from pathlib import Path

# Local imports
from extractor import VideoExtractor

# Configuration
ctk.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Video Image Extractor")
        self.geometry("600x520")
        self.resizable(False, False)

        # Variables
        self.video_path_var = ctk.StringVar(value="")
        self.output_dir_var = ctk.StringVar(value="")
        self.use_default_dir_var = ctk.BooleanVar(value=True)
        self.image_format_var = ctk.StringVar(value="JPG")
        self.use_sync_var = ctk.BooleanVar(value=False)
        self.reference_image_var = ctk.StringVar(value="")
        self.start_time_var = ctk.StringVar(value="")
        self.end_time_var = ctk.StringVar(value="")

        # Set default output dir to 'output' inside the repo
        self.default_output_dir = Path(__file__).parent / "output"
        self.output_dir_var.set(str(self.default_output_dir))

        self.extractor = None

        self.setup_ui()

    def setup_ui(self):
        # 1. Video Selection
        self.video_frame = ctk.CTkFrame(self)
        self.video_frame.pack(pady=10, padx=20, fill="x")
        
        self.select_video_btn = ctk.CTkButton(self.video_frame, text="Select Video", command=self.select_video)
        self.select_video_btn.pack(side="left", padx=10, pady=10)
        
        self.video_label = ctk.CTkLabel(self.video_frame, textvariable=self.video_path_var, width=400, anchor="w")
        self.video_label.pack(side="left", fill="x", expand=True, padx=10)

        # 2. Extract Options
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.pack(pady=10, padx=20, fill="x")

        self.format_label = ctk.CTkLabel(self.options_frame, text="Image Format:")
        self.format_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        
        self.format_dropdown = ctk.CTkOptionMenu(
            self.options_frame, 
            values=["JPG", "PNG", "BMP"],
            variable=self.image_format_var
        )
        self.format_dropdown.grid(row=0, column=1, padx=10, pady=10, sticky="w")

        self.default_dir_checkbox = ctk.CTkCheckBox(
            self.options_frame,
            text="Use default output folder (./output)",
            variable=self.use_default_dir_var,
            command=self.toggle_custom_dir
        )
        self.default_dir_checkbox.grid(row=1, column=0, columnspan=2, padx=10, pady=(10, 5), sticky="w")

        self.custom_dir_btn = ctk.CTkButton(
            self.options_frame,
            text="Select Custom Output Folder",
            command=self.select_output_dir,
            state="disabled"
        )
        self.custom_dir_btn.grid(row=2, column=0, padx=10, pady=5, sticky="w")

        self.output_label = ctk.CTkLabel(self.options_frame, textvariable=self.output_dir_var, width=300, anchor="w", text_color="gray")
        self.output_label.grid(row=2, column=1, padx=10, sticky="w")

        # Sync Feature
        self.sync_checkbox = ctk.CTkCheckBox(
            self.options_frame,
            text="Sync specific frame with reference image",
            variable=self.use_sync_var,
            command=self.toggle_sync_options
        )
        self.sync_checkbox.grid(row=3, column=0, columnspan=2, padx=10, pady=(10, 5), sticky="w")

        self.custom_sync_btn = ctk.CTkButton(
            self.options_frame,
            text="Select Reference Image",
            command=self.select_reference_image,
            state="disabled"
        )
        self.custom_sync_btn.grid(row=4, column=0, padx=10, pady=5, sticky="w")

        self.sync_label = ctk.CTkLabel(self.options_frame, textvariable=self.reference_image_var, width=300, anchor="w", text_color="gray")
        self.sync_label.grid(row=4, column=1, padx=10, sticky="w")

        # Trimming Feature
        self.trim_label = ctk.CTkLabel(self.options_frame, text="Trim Video (leave blank for full):")
        self.trim_label.grid(row=5, column=0, padx=10, pady=(10, 0), sticky="w")
        
        self.trim_frame = ctk.CTkFrame(self.options_frame, fg_color="transparent")
        self.trim_frame.grid(row=6, column=0, columnspan=2, padx=10, pady=(5, 10), sticky="w")
        
        self.start_label = ctk.CTkLabel(self.trim_frame, text="Start time:")
        self.start_label.pack(side="left", padx=(0, 5))
        self.start_input = ctk.CTkEntry(self.trim_frame, textvariable=self.start_time_var, width=90, placeholder_text="00:00:00")
        self.start_input.pack(side="left", padx=5)

        self.end_label = ctk.CTkLabel(self.trim_frame, text="End time:")
        self.end_label.pack(side="left", padx=(15, 5))
        self.end_input = ctk.CTkEntry(self.trim_frame, textvariable=self.end_time_var, width=90, placeholder_text="00:00:00")
        self.end_input.pack(side="left", padx=5)

        # 3. Action / Progress
        self.action_frame = ctk.CTkFrame(self)
        self.action_frame.pack(pady=10, padx=20, fill="x")

        self.extract_btn = ctk.CTkButton(
            self.action_frame, 
            text="Extract Frames", 
            command=self.start_extraction,
            fg_color="green",
            hover_color="darkgreen"
        )
        self.extract_btn.pack(pady=(10, 5))

        self.progress_bar = ctk.CTkProgressBar(self.action_frame, mode="determinate")
        self.progress_bar.pack(pady=5, padx=20, fill="x")
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(self.action_frame, text="Ready.")
        self.status_label.pack(pady=(0, 10))

    def select_video(self):
        filetypes = (
            ("Video files", "*.mp4 *.avi *.mkv *.mov"),
            ("All files", "*.*")
        )
        filename = filedialog.askopenfilename(
            title="Select a video file",
            initialdir="/",
            filetypes=filetypes
        )
        if filename:
            self.video_path_var.set(filename)

    def toggle_custom_dir(self):
        if self.use_default_dir_var.get():
            self.custom_dir_btn.configure(state="disabled")
            self.output_dir_var.set(str(self.default_output_dir))
            self.output_label.configure(text_color="gray")
        else:
            self.custom_dir_btn.configure(state="normal")
            self.output_dir_var.set("No custom directory selected")
            self.output_label.configure(text_color="white")

    def toggle_sync_options(self):
        if self.use_sync_var.get():
            self.custom_sync_btn.configure(state="normal")
            if not self.reference_image_var.get() or self.reference_image_var.get() == "No reference image selected":
                self.reference_image_var.set("No reference image selected")
            self.sync_label.configure(text_color="white")
        else:
            self.custom_sync_btn.configure(state="disabled")
            self.sync_label.configure(text_color="gray")

    def select_output_dir(self):
        dirname = filedialog.askdirectory(
            title="Select Output Folder",
            initialdir="/"
        )
        if dirname:
            self.output_dir_var.set(dirname)

    def select_reference_image(self):
        filetypes = (
            ("Image files", "*.jpg *.jpeg *.png *.bmp"),
            ("All files", "*.*")
        )
        filename = filedialog.askopenfilename(
            title="Select a reference image",
            initialdir="/",
            filetypes=filetypes
        )
        if filename:
            self.reference_image_var.set(filename)

    def set_ui_state(self, is_extracting):
        state = "disabled" if is_extracting else "normal"
        self.select_video_btn.configure(state=state)
        self.format_dropdown.configure(state=state)
        self.default_dir_checkbox.configure(state=state)
        self.sync_checkbox.configure(state=state)
        self.start_input.configure(state=state)
        self.end_input.configure(state=state)
        
        if not is_extracting and not self.use_default_dir_var.get():
            self.custom_dir_btn.configure(state="normal")
        else:
            self.custom_dir_btn.configure(state="disabled")

        if not is_extracting and self.use_sync_var.get():
            self.custom_sync_btn.configure(state="normal")
        else:
            self.custom_sync_btn.configure(state="disabled")
            
        if is_extracting:
            self.extract_btn.configure(text="Cancel", fg_color="red", hover_color="darkred", command=self.cancel_extraction)
        else:
            self.extract_btn.configure(text="Extract Frames", fg_color="green", hover_color="darkgreen", command=self.start_extraction)

    def start_extraction(self):
        video_path = self.video_path_var.get()
        output_dir = self.output_dir_var.get()
        ref_image = self.reference_image_var.get() if self.use_sync_var.get() else None

        if not video_path:
            messagebox.showerror("Error", "Please select a video file first.")
            return

        if not output_dir or output_dir == "No custom directory selected":
            messagebox.showerror("Error", "Please select a valid output directory.")
            return

        if self.use_sync_var.get() and (not ref_image or ref_image == "No reference image selected"):
            messagebox.showerror("Error", "Sync is enabled but no reference image selected.")
            return

        self.set_ui_state(True)
        self.progress_bar.set(0)
        self.status_label.configure(text="Starting extraction...")

        self.extractor = VideoExtractor(
            video_path=video_path,
            output_dir=output_dir,
            image_format=self.image_format_var.get(),
            reference_image_path=ref_image,
            start_time=self.start_time_var.get(),
            end_time=self.end_time_var.get(),
            progress_callback=self.update_progress,
            completion_callback=self.extraction_complete,
            error_callback=self.extraction_error
        )
        self.extractor.start()

    def cancel_extraction(self):
        if self.extractor:
            self.extractor.cancel()
        self.status_label.configure(text="Cancelling...")

    def update_progress(self, progress, frame_count, total_frames, phase="Extracting"):
        # UI updates must be scheduled on the main thread, or ctk can handle it if it's thread-safe enough
        # Actually in tkinter, updating UI from a thread directly might cause crashes on some platforms,
        # but custom tkinter often handles simple `.after()` calls or we can use `.after()` to be safe.
        self.after(0, self._update_progress_ui, progress, frame_count, total_frames, phase)

    def _update_progress_ui(self, progress, frame_count, total_frames, phase):
        if phase == "Scanning":
            if total_frames > 0:
                self.progress_bar.set(frame_count / total_frames)
            else:
                self.progress_bar.set(0)
            self.status_label.configure(text=f"Scanning for reference: checked {frame_count} frames")
        else:
            self.progress_bar.set(progress)
            if total_frames > 0:
                self.status_label.configure(text=f"Extracting: {frame_count}/{total_frames} frames")
            else:
                self.status_label.configure(text=f"Extracting: {frame_count} frames (total unknown)")

    def extraction_complete(self, target_folder, frame_count):
        self.after(0, self._extraction_complete_ui, target_folder, frame_count)

    def _extraction_complete_ui(self, target_folder, frame_count):
        self.set_ui_state(False)
        self.progress_bar.set(1.0)
        
        if self.extractor and self.extractor.is_cancelled:
            self.status_label.configure(text=f"Cancelled. Saved {frame_count} frames to {target_folder}.")
            messagebox.showinfo("Cancelled", f"Extraction cancelled after {frame_count} frames.")
        else:
            self.status_label.configure(text=f"Done! Saved {frame_count} frames to {target_folder}.")
            messagebox.showinfo("Success", f"Extraction complete.\nSaved {frame_count} frames.")

    def extraction_error(self, error_msg):
        self.after(0, self._extraction_error_ui, error_msg)

    def _extraction_error_ui(self, error_msg):
        self.set_ui_state(False)
        self.status_label.configure(text="Error occurred.")
        messagebox.showerror("Extraction Error", f"An error occurred:\n{error_msg}")


if __name__ == "__main__":
    app = App()
    app.mainloop()
