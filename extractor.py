import cv2
import os
import threading
import numpy as np
from pathlib import Path


class VideoExtractor:
    def __init__(self, video_path, output_dir, image_format, reference_image_path, start_time, end_time, progress_callback, completion_callback, error_callback):
        self.video_path = Path(video_path)
        self.output_dir = Path(output_dir)
        self.image_format = image_format.lower()
        self.reference_image_path = reference_image_path
        self.start_time_str = start_time
        self.end_time_str = end_time
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback
        self.error_callback = error_callback
        self.is_cancelled = False

    def parse_time_to_seconds(self, time_str):
        if not time_str or not time_str.strip():
            return None
        parts = time_str.strip().split(':')
        try:
            if len(parts) == 1:
                return float(parts[0])
            elif len(parts) == 2:
                return float(parts[0]) * 60 + float(parts[1])
            elif len(parts) == 3:
                return float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
        except ValueError:
            raise ValueError(f"Invalid time format: {time_str}. Use HH:MM:SS, MM:SS, or Seconds.")
        return None

    def get_unique_output_folder(self):
        base_name = self.video_path.stem
        target_dir = self.output_dir / base_name
        
        index = 1
        while target_dir.exists():
            target_dir = self.output_dir / f"{base_name}_{index}"
            index += 1
            
        return target_dir

    def extract_frames(self):
        try:
            if not self.video_path.exists():
                raise FileNotFoundError(f"Video file not found: {self.video_path}")

            target_folder = self.get_unique_output_folder()
            target_folder.mkdir(parents=True, exist_ok=True)

            cap = cv2.VideoCapture(str(self.video_path))
            if not cap.isOpened():
                raise Exception("Failed to open video file.")

            fps = cap.get(cv2.CAP_PROP_FPS)
            if fps <= 0:
                fps = 30.0 # fallback just in case

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if total_frames <= 0:
                total_frames = None

            try:
                start_sec = self.parse_time_to_seconds(self.start_time_str)
                end_sec = self.parse_time_to_seconds(self.end_time_str)
            except ValueError as ve:
                raise Exception(str(ve))

            start_frame = int(start_sec * fps) if start_sec is not None else 0
            end_frame = int(end_sec * fps) if end_sec is not None else (total_frames if total_frames else float('inf'))

            if start_frame > 0:
                cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

            if total_frames:
                expected_frames = max(0, min(end_frame, total_frames) - start_frame)
            else:
                expected_frames = 0

            frame_count = 0

            # Reference frame sync phase
            if self.reference_image_path:
                ref_img = cv2.imread(self.reference_image_path)
                if ref_img is None:
                    raise Exception(f"Failed to load reference image: {self.reference_image_path}")
                
                # Preprocess reference image for fast comparison
                ref_gray = cv2.cvtColor(ref_img, cv2.COLOR_BGR2GRAY)
                ref_gray = cv2.resize(ref_gray, (256, 256)).astype(int)
                
                best_diff = float('inf')
                best_match_frame_index = 0
                scan_count = 0
                
                while True:
                    if self.is_cancelled:
                        cap.release()
                        return

                    current_pos = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
                    if current_pos > end_frame:
                        break

                    ret, frame = cap.read()
                    if not ret:
                        break  # End of video reached without near-exact match

                    # Compare frame
                    frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    frame_gray_resized = cv2.resize(frame_gray, (256, 256)).astype(int)
                    
                    # Mean Absolute Difference
                    diff = np.mean(np.abs(ref_gray - frame_gray_resized))
                    
                    if diff < best_diff:
                        best_diff = diff
                        best_match_frame_index = current_pos - 1 # cap.read() advances pos by 1
                    
                    if diff < 5.0:  # Threshold for near-exact match
                        best_match_frame_index = current_pos - 1
                        break
                        
                    scan_count += 1
                    if scan_count % 30 == 0:  # Update progress periodically
                        if self.progress_callback:
                            self.progress_callback(0, scan_count, expected_frames, phase="Scanning")
                            
                # Seek to the best matched frame
                cap.set(cv2.CAP_PROP_POS_FRAMES, best_match_frame_index)
                
                ret, frame = cap.read()
                if not ret:
                    raise Exception("Failed to read the matched frame after seeking.")
                    
                # Save the matched frame as frame 000
                frame_name = f"frame_{frame_count:06d}.{self.image_format}"
                frame_path = target_folder / frame_name
                cv2.imwrite(str(frame_path), frame)
                frame_count += 1
                            
            # Regular extraction phase
            while True:
                if self.is_cancelled:
                    cap.release()
                    return

                current_pos = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
                if current_pos > end_frame:
                    break

                ret, frame = cap.read()
                if not ret:
                    break

                frame_name = f"frame_{frame_count:06d}.{self.image_format}"
                frame_path = target_folder / frame_name
                
                # Save the frame
                cv2.imwrite(str(frame_path), frame)
                frame_count += 1

                # Update progress
                if self.progress_callback:
                    if expected_frames > 0:
                        current_pos = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
                        progress = min(1.0, (current_pos - start_frame) / expected_frames)
                        self.progress_callback(progress, frame_count, expected_frames, phase="Extracting")
                    else:
                        self.progress_callback(0, frame_count, 0, phase="Extracting")

            cap.release()
            
            if self.completion_callback:
                self.completion_callback(str(target_folder), frame_count)

        except Exception as e:
            if self.error_callback:
                self.error_callback(str(e))

    def start(self):
        self.thread = threading.Thread(target=self.extract_frames, daemon=True)
        self.thread.start()

    def cancel(self):
        self.is_cancelled = True
