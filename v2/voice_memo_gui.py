import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import subprocess
import threading
import datetime
import time
import sounddevice as sd
import numpy as np

# --- Configuration (initially from invisible_voice_memo.py) ---
DEFAULT_SAVE_DIR = os.path.join(os.path.expanduser("~"), "voice_memos")

# Get the current script directory to build absolute paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
VOICE_MEMO_SCRIPT_PATH = os.path.join(SCRIPT_DIR, "invisible_voice_memo.py")
VENV_PYTHON_PATH = os.path.join(SCRIPT_DIR, "..", "new_venv", "Scripts", "python.exe")

class VoiceMemoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Invisible Voice Memo Manager")
        self.root.geometry("800x600")

        self.voice_memo_process = None
        self.mic_test_stream = None
        self.current_save_dir = tk.StringVar(value=DEFAULT_SAVE_DIR)
        
        # Ensure default save directory exists
        os.makedirs(DEFAULT_SAVE_DIR, exist_ok=True)

        self.create_widgets()
        self.load_memo_files()

    def create_widgets(self):
        # --- Controls Frame ---
        controls_frame = ttk.LabelFrame(self.root, text="Voice Memo Controls", padding="10")
        controls_frame.pack(pady=10, padx=10, fill="x")

        # Save Directory
        ttk.Label(controls_frame, text="Sync Folder:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.save_dir_entry = ttk.Entry(controls_frame, textvariable=self.current_save_dir, width=60, state="readonly")
        self.save_dir_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(controls_frame, text="Browse", command=self.browse_save_dir).grid(row=0, column=2, padx=5, pady=5)

        # Start/Stop Buttons
        self.start_button = ttk.Button(controls_frame, text="Start Voice Memo", command=self.start_voice_memo)
        self.start_button.grid(row=1, column=0, padx=5, pady=5, sticky="ew")
        self.stop_button = ttk.Button(controls_frame, text="Stop Voice Memo", command=self.stop_voice_memo, state="disabled")
        self.stop_button.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        # --- Microphone Test Frame ---
        mic_frame = ttk.LabelFrame(self.root, text="Microphone Test", padding="10")
        mic_frame.pack(pady=10, padx=10, fill="x")

        ttk.Label(mic_frame, text="Mic Level:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.mic_level_bar = ttk.Progressbar(mic_frame, orient="horizontal", length=200, mode="determinate")
        self.mic_level_bar.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.mic_test_button = ttk.Button(mic_frame, text="Start Mic Test", command=self.toggle_mic_test)
        self.mic_test_button.grid(row=0, column=2, padx=5, pady=5)

        # --- Memos Viewer Frame ---
        memos_frame = ttk.LabelFrame(self.root, text="Saved Memos", padding="10")
        memos_frame.pack(pady=10, padx=10, fill="both", expand=True)
        memos_frame.grid_columnconfigure(0, weight=1)
        memos_frame.grid_rowconfigure(0, weight=1)

        self.memo_listbox = tk.Listbox(memos_frame, height=10)
        self.memo_listbox.grid(row=0, column=0, padx=5, pady=5, sticky="nsew")
        self.memo_listbox.bind("<<ListboxSelect>>", self.display_selected_memo)

        memo_scrollbar = ttk.Scrollbar(memos_frame, orient="vertical", command=self.memo_listbox.yview)
        memo_scrollbar.grid(row=0, column=1, sticky="ns")
        self.memo_listbox.config(yscrollcommand=memo_scrollbar.set)

        self.memo_content_text = tk.Text(memos_frame, height=10, wrap="word", state="disabled")
        self.memo_content_text.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="nsew")

        ttk.Button(memos_frame, text="Refresh Memos", command=self.load_memo_files).grid(row=2, column=0, columnspan=2, pady=5)

    def browse_save_dir(self):
        new_dir = filedialog.askdirectory(initialdir=self.current_save_dir.get())
        if new_dir:
            self.current_save_dir.set(new_dir)
            os.makedirs(new_dir, exist_ok=True)
            # Potentially update the invisible_voice_memo.py script or its config here
            # For now, this just updates the display and ensures the dir exists.
            messagebox.showinfo("Folder Changed", f"Save directory set to: {new_dir}. "
                                                 f"Please restart the voice memo process if it was running.")
            self.load_memo_files()

    def start_voice_memo(self):
        if self.voice_memo_process is None or self.voice_memo_process.poll() is not None:
            # Pass the SAVE_DIR as an environment variable or command-line argument
            # For now, we assume invisible_voice_memo.py reads DEFAULT_SAVE_DIR.
            # We'll need to modify invisible_voice_memo.py to accept this.
            env = os.environ.copy()
            env['VOICE_MEMO_SAVE_DIR'] = self.current_save_dir.get()
            
            command = [VENV_PYTHON_PATH, VOICE_MEMO_SCRIPT_PATH]
            
            # Debug: Check if files exist
            if not os.path.exists(VENV_PYTHON_PATH):
                messagebox.showerror("Error", f"Python executable not found at: {VENV_PYTHON_PATH}")
                return
            
            if not os.path.exists(VOICE_MEMO_SCRIPT_PATH):
                messagebox.showerror("Error", f"Voice memo script not found at: {VOICE_MEMO_SCRIPT_PATH}")
                return
            
            try:
                self.voice_memo_process = subprocess.Popen(command, env=env, 
                                                            stdout=subprocess.PIPE, 
                                                            stderr=subprocess.PIPE,
                                                            creationflags=subprocess.DETACHED_PROCESS # Detach from parent
                                                            )
                messagebox.showinfo("Voice Memo", "Invisible Voice Memo started in background.")
                self.start_button.config(state="disabled")
                self.stop_button.config(state="enabled")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to start voice memo: {e}\n\nPython: {VENV_PYTHON_PATH}\nScript: {VOICE_MEMO_SCRIPT_PATH}")
        else:
            messagebox.showwarning("Voice Memo", "Voice Memo is already running.")

    def stop_voice_memo(self):
        if self.voice_memo_process and self.voice_memo_process.poll() is None:
            try:
                # Terminate the process gently
                self.voice_memo_process.terminate()
                self.voice_memo_process.wait(timeout=5) # Wait for it to terminate
                if self.voice_memo_process.poll() is None: # If still running, kill it
                    self.voice_memo_process.kill()
                messagebox.showinfo("Voice Memo", "Invisible Voice Memo stopped.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to stop voice memo: {e}")
            finally:
                self.voice_memo_process = None
                self.start_button.config(state="enabled")
                self.stop_button.config(state="disabled")
        else:
            messagebox.showwarning("Voice Memo", "Voice Memo is not running.")
            self.voice_memo_process = None
            self.start_button.config(state="enabled")
            self.stop_button.config(state="disabled")

    def load_memo_files(self):
        self.memo_listbox.delete(0, tk.END)
        memo_files = []
        try:
            for filename in os.listdir(self.current_save_dir.get()):
                if filename.endswith(".md"):
                    memo_files.append(filename)
            memo_files.sort(reverse=True) # Show newest first
            for f in memo_files:
                self.memo_listbox.insert(tk.END, f)
        except FileNotFoundError:
            messagebox.showwarning("Warning", f"Save directory not found: {self.current_save_dir.get()}")
            os.makedirs(self.current_save_dir.get(), exist_ok=True) # Create if not exists
        except Exception as e:
            messagebox.showerror("Error", f"Could not load memo files: {e}")

    def display_selected_memo(self, event):
        selected_indices = self.memo_listbox.curselection()
        if not selected_indices:
            return
        
        selected_file_name = self.memo_listbox.get(selected_indices[0])
        file_path = os.path.join(self.current_save_dir.get(), selected_file_name)

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.memo_content_text.config(state="normal")
            self.memo_content_text.delete("1.0", tk.END)
            self.memo_content_text.insert(tk.END, content)
            self.memo_content_text.config(state="disabled")
        except FileNotFoundError:
            messagebox.showerror("Error", f"File not found: {selected_file_name}")
            self.memo_content_text.config(state="normal")
            self.memo_content_text.delete("1.0", tk.END)
            self.memo_content_text.config(state="disabled")
        except Exception as e:
            messagebox.showerror("Error", f"Could not read file: {e}")

    def toggle_mic_test(self):
        if self.mic_test_stream is None:
            self.start_mic_test()
            self.mic_test_button.config(text="Stop Mic Test")
        else:
            self.stop_mic_test()
            self.mic_test_button.config(text="Start Mic Test")

    def start_mic_test(self):
        try:
            def mic_callback(indata, frames, time_info, status):
                volume_norm = np.linalg.norm(indata) * 10
                self.root.after(0, lambda: self.mic_level_bar.config(value=volume_norm))

            self.mic_test_stream = sd.InputStream(callback=mic_callback, channels=1, samplerate=16000)
            self.mic_test_stream.start()
            messagebox.showinfo("Mic Test", "Microphone test started. Speak to see the level bar react.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start mic test: {e}")
            self.mic_test_stream = None
            self.mic_test_button.config(text="Start Mic Test")

    def stop_mic_test(self):
        if self.mic_test_stream:
            self.mic_test_stream.stop()
            self.mic_test_stream.close()
            self.mic_test_stream = None
            self.mic_level_bar.config(value=0)
            messagebox.showinfo("Mic Test", "Microphone test stopped.")

    def on_closing(self):
        if self.voice_memo_process and self.voice_memo_process.poll() is None:
            if messagebox.askyesno("Exit", "Voice memo process is running. Do you want to stop it before exiting?"):
                self.stop_voice_memo()
            else:
                # User chose not to stop, detach and exit GUI
                self.root.destroy()
                return # Exit without further actions
        
        self.stop_mic_test() # Stop mic test if running
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = VoiceMemoApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
