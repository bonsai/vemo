"""
Simple UI Debug Version - Just test the interface components
"""

import tkinter as tk
from tkinter import ttk, messagebox
import os
import datetime

class SimpleVoiceMemoApp:
    """Simple version to test UI components"""
    
    def __init__(self):
        print("Creating simple UI test...")
        self.root = tk.Tk()
        self.root.title("Voice Memo V6 - Simple Debug")
        self.root.geometry("700x500")
        self.root.resizable(False, False)
        
        self.setup_gui()
        
    def setup_gui(self):
        """Setup the GUI components"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="5")
        main_frame.pack(fill='both', expand=True)
        
        # Top status bar
        self.create_status_bar(main_frame)
        
        # Volume indicator
        self.create_volume_indicator(main_frame)
        
        # Transaction viewer
        self.create_transaction_viewer(main_frame)
        
    def create_status_bar(self, parent):
        """Create the top status bar"""
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill='x', pady=5)
        
        # CLEAR button
        clear_btn = ttk.Button(status_frame, text="CLEAR", width=8)
        clear_btn.pack(side='left', padx=5)
        
        # Language selector
        lang_frame = ttk.Frame(status_frame)
        lang_frame.pack(side='left', padx=10)
        
        ttk.Label(lang_frame, text="Lang:").pack(side='left')
        lang_combo = ttk.Combobox(lang_frame, values=['auto', 'en', 'ja'], width=6, state="readonly")
        lang_combo.set('auto')
        lang_combo.pack(side='left', padx=2)
        
        # Status text
        status_text_frame = ttk.Frame(status_frame)
        status_text_frame.pack(side='left', fill='x', expand=True, padx=10)
        
        status_label = ttk.Label(status_text_frame, text="Status: Listening...", font=('Arial', 11, 'bold'), anchor='center')
        status_label.pack(fill='x')
        
        # SWAP button
        swap_btn = ttk.Button(status_frame, text="SWAP", width=6)
        swap_btn.pack(side='right', padx=2)
        
        # Model info
        model_frame = ttk.Frame(status_frame)
        model_frame.pack(side='right', padx=5)
        
        ttk.Label(model_frame, text="Model:").pack(side='left')
        ttk.Label(model_frame, text="small", font=('Arial', 10, 'bold')).pack(side='left', padx=2)
        
    def create_volume_indicator(self, parent):
        """Create the volume indicator"""
        volume_frame = ttk.Frame(parent)
        volume_frame.pack(fill='x', pady=10)
        
        canvas = tk.Canvas(volume_frame, height=80, bg='#FAFAFA', highlightthickness=0)
        canvas.pack(fill='x', padx=20)
        
        # Create a simple dot in the center
        center_x, center_y = 350, 40
        dot_size = 25
        
        # Glow effect
        glow = canvas.create_oval(
            center_x - dot_size - 5, center_y - dot_size - 5,
            center_x + dot_size + 5, center_y + dot_size + 5,
            fill='', outline='#C8E6C9', width=2
        )
        
        # Main dot
        dot = canvas.create_oval(
            center_x - dot_size, center_y - dot_size,
            center_x + dot_size, center_y + dot_size,
            fill='#4CAF50', outline='#388E3C', width=2
        )
        
    def create_transaction_viewer(self, parent):
        """Create the transaction viewer"""
        viewer_frame = ttk.Frame(parent)
        viewer_frame.pack(fill='both', expand=True, pady=5)
        
        # Header
        header_frame = ttk.Frame(viewer_frame)
        header_frame.pack(fill='x', padx=16, pady=(16, 8))
        
        title_label = ttk.Label(header_frame, text="📝 Recent Transcriptions", font=('Arial', 14, 'bold'))
        title_label.pack(side='left')
        
        refresh_btn = ttk.Button(header_frame, text="⟲", width=3)
        refresh_btn.pack(side='right')
        
        # Scrollable area
        canvas_frame = ttk.Frame(viewer_frame)
        canvas_frame.pack(fill='both', expand=True, padx=16, pady=8)
        
        canvas = tk.Canvas(canvas_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Add some sample cards
        self.create_sample_cards(scrollable_frame)
        
    def create_sample_cards(self, parent):
        """Create sample transaction cards"""
        sample_data = [
            ("14:30:22", "This is a sample transcription for testing the UI layout and functionality..."),
            ("14:28:15", "Another test transcription to show how multiple cards look in the interface..."),
            ("14:26:08", "Short test message."),
            ("14:24:33", "A longer transcription example that demonstrates text wrapping and truncation features..."),
            ("14:22:11", "Final test entry for the UI demonstration.")
        ]
        
        for time_str, text in sample_data:
            self.create_card(parent, time_str, text)
    
    def create_card(self, parent, time_str, text):
        """Create a single transaction card"""
        card_frame = ttk.Frame(parent, relief='solid', borderwidth=1)
        card_frame.pack(fill='x', pady=4, ipady=8, ipadx=12)
        
        content_frame = ttk.Frame(card_frame)
        content_frame.pack(fill='x')
        
        # Time label
        time_label = ttk.Label(content_frame, text=time_str, font=('Arial', 10, 'bold'), foreground='#757575')
        time_label.pack(side='left', anchor='nw')
        
        # Copy button
        copy_btn = ttk.Button(content_frame, text="📋", width=3, command=lambda: self.copy_text(text))
        copy_btn.pack(side='right', padx=(8, 0))
        
        # Preview text
        preview_frame = ttk.Frame(content_frame)
        preview_frame.pack(fill='x', padx=(8, 8))
        
        display_text = text[:47] + "..." if len(text) > 50 else text
        
        preview_label = ttk.Label(preview_frame, text=display_text, font=('Arial', 11), foreground='#212121', wraplength=400)
        preview_label.pack(fill='x')
        
        # Add hover effect
        def on_enter(event):
            card_frame.configure(relief='raised', borderwidth=2)
        
        def on_leave(event):
            card_frame.configure(relief='solid', borderwidth=1)
        
        card_frame.bind("<Enter>", on_enter)
        card_frame.bind("<Leave>", on_leave)
        
        for child in card_frame.winfo_children():
            child.bind("<Enter>", on_enter)
            child.bind("<Leave>", on_leave)
    
    def copy_text(self, text):
        """Copy text to clipboard and show feedback"""
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            
            # Show toast notification
            toast = tk.Toplevel(self.root)
            toast.title("")
            toast.geometry("300x80")
            toast.transient(self.root)
            toast.configure(bg='#323232')
            toast.overrideredirect(True)
            
            # Center the toast
            toast.update_idletasks()
            x = (toast.winfo_screenwidth() // 2) - (300 // 2)
            y = (toast.winfo_screenheight() // 2) - (80 // 2)
            toast.geometry(f"300x80+{x}+{y}")
            
            toast_label = tk.Label(toast, text="📋 Copied to clipboard!", font=('Arial', 12), bg='#323232', fg='white', pady=20)
            toast_label.pack(fill='both', expand=True)
            
            toast.after(2000, toast.destroy)
            
        except Exception as e:
            messagebox.showerror("Copy Error", f"Failed to copy: {e}")

def main():
    """Main function"""
    try:
        print("Starting simple UI debug...")
        app = SimpleVoiceMemoApp()
        print("UI created, starting main loop...")
        app.root.mainloop()
        print("Application closed")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()