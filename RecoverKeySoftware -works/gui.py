import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import logging
import threading
from typing import Dict

class KeyRecoveryGUI:
    """GUI for the Key Recovery Software"""
    
    def __init__(self, recovery_engine):
        self.recovery_engine = recovery_engine
        self.root = None
        self.setup_gui()
        
    def setup_gui(self):
        """Initialize the GUI components"""
        self.root = tk.Tk()
        self.root.title("RecoverKeySoftware - Windows Product Key Recovery")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Set minimum size
        self.root.minsize(800, 600)
        
        self.create_widgets()
        
    def create_widgets(self):
        """Create all GUI widgets"""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="15")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, 
                               text="RecoverKeySoftware", 
                               font=("Arial", 18, "bold"),
                               foreground="#2c3e50")
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 10))
        
        # Subtitle
        subtitle_label = ttk.Label(main_frame,
                                  text="Recover Windows & Office Product Keys",
                                  font=("Arial", 10),
                                  foreground="#7f8c8d")
        subtitle_label.grid(row=1, column=0, columnspan=2, pady=(0, 20))
        
        # Description
        desc_text = "This tool helps recover product keys for Windows, Office, and other Microsoft products from your system. For best results, run as Administrator."
        desc_label = ttk.Label(main_frame, text=desc_text, wraplength=700, justify=tk.CENTER)
        desc_label.grid(row=2, column=0, columnspan=2, pady=(0, 20))
        
        # Buttons frame
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=3, column=0, columnspan=2, pady=(0, 20))
        
        # Scan button
        self.scan_button = ttk.Button(button_frame, 
                                     text="🔍 Scan for Product Keys", 
                                     command=self.start_scan,
                                     width=20)
        self.scan_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Export button
        self.export_button = ttk.Button(button_frame, 
                                       text="💾 Export to File", 
                                       command=self.export_keys,
                                       state=tk.DISABLED,
                                       width=15)
        self.export_button.pack(side=tk.LEFT, padx=(0, 10))
        
        # Clear button
        self.clear_button = ttk.Button(button_frame, 
                                      text="🗑️ Clear Results", 
                                      command=self.clear_results,
                                      width=15)
        self.clear_button.pack(side=tk.LEFT)
        
        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Results frame with notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=5, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        # Windows tab
        self.windows_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.windows_frame, text="Windows Keys")
        
        # Office tab
        self.office_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.office_frame, text="Office Keys")
        
        # System Info tab
        self.system_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.system_frame, text="System Information")
        
        # Create text areas for each tab
        self.windows_text = scrolledtext.ScrolledText(self.windows_frame, wrap=tk.WORD, height=15, font=("Consolas", 9))
        self.windows_text.pack(fill=tk.BOTH, expand=True)
        
        self.office_text = scrolledtext.ScrolledText(self.office_frame, wrap=tk.WORD, height=15, font=("Consolas", 9))
        self.office_text.pack(fill=tk.BOTH, expand=True)
        
        self.system_text = scrolledtext.ScrolledText(self.system_frame, wrap=tk.WORD, height=15, font=("Consolas", 9))
        self.system_text.pack(fill=tk.BOTH, expand=True)
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready to scan for product keys...")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, padding="5")
        status_bar.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Initialize text areas with placeholder
        self._initialize_text_areas()
        
    def _initialize_text_areas(self):
        """Initialize text areas with help text"""
        help_text = "Click 'Scan for Product Keys' to begin recovery process..."
        
        self.windows_text.insert(tk.END, help_text)
        self.windows_text.config(state=tk.DISABLED)
        
        self.office_text.insert(tk.END, help_text)
        self.office_text.config(state=tk.DISABLED)
        
        self.system_text.insert(tk.END, help_text)
        self.system_text.config(state=tk.DISABLED)
        
    def start_scan(self):
        """Start the key scanning process in a separate thread"""
        self.scan_button.config(state=tk.DISABLED)
        self.export_button.config(state=tk.DISABLED)
        self.progress.start(10)
        self.status_var.set("Scanning for product keys... This may take a few moments.")
        
        # Clear previous results
        self._clear_text_areas()
        
        # Run scan in separate thread to keep GUI responsive
        scan_thread = threading.Thread(target=self.perform_scan)
        scan_thread.daemon = True
        scan_thread.start()
        
    def perform_scan(self):
        """Perform the actual key scanning"""
        try:
            # Get all keys
            all_keys = self.recovery_engine.get_all_keys()
            
            # Update GUI in main thread
            self.root.after(0, self.display_results, all_keys)
            
        except Exception as e:
            logging.error(f"Scan error: {e}")
            self.root.after(0, self.show_error, f"Scan failed: {str(e)}")
            
    def display_results(self, keys_data: Dict[str, Dict[str, str]]):
        """Display the scan results in the appropriate text areas"""
        self.progress.stop()
        self.scan_button.config(state=tk.NORMAL)
        self.export_button.config(state=tk.NORMAL)
        
        # Store keys data for export
        self.current_keys_data = keys_data
        
        # Display results in respective tabs
        self._display_windows_results(keys_data.get("Windows", {}))
        self._display_office_results(keys_data.get("Office", {}))
        self._display_system_results(keys_data.get("System Information", {}))
        
        # Show summary
        windows_count = len(keys_data.get("Windows", {}))
        office_count = len(keys_data.get("Office", {}))
        
        if windows_count > 0 or office_count > 0:
            self.status_var.set(f"Scan completed! Found {windows_count} Windows keys and {office_count} Office keys.")
            messagebox.showinfo("Scan Complete", 
                              f"Scan completed successfully!\n\n"
                              f"Windows keys found: {windows_count}\n"
                              f"Office keys found: {office_count}")
        else:
            self.status_var.set("Scan completed but no product keys were found.")
            messagebox.showwarning("No Keys Found", 
                                 "No product keys were found during the scan.\n\n"
                                 "Possible reasons:\n"
                                 "- Running without Administrator privileges\n"
                                 "- Digital license activation (no recoverable key)\n"
                                 "- Office subscription (Click-to-Run)\n"
                                 "- No Microsoft products installed")
            
    def _display_windows_results(self, windows_data: Dict[str, str]):
        """Display Windows key results"""
        self.windows_text.config(state=tk.NORMAL)
        self.windows_text.delete(1.0, tk.END)
        
        if not windows_data:
            self.windows_text.insert(tk.END, "No Windows product keys found.\n\n")
            self.windows_text.insert(tk.END, "Possible reasons:\n")
            self.windows_text.insert(tk.END, "- Digital license activation\n")
            self.windows_text.insert(tk.END, "- Running without Administrator rights\n")
            self.windows_text.insert(tk.END, "- OEM embedded key not accessible\n")
        else:
            for method, key in windows_data.items():
                self.windows_text.insert(tk.END, f"{method}:\n", "heading")
                self.windows_text.insert(tk.END, f"{key}\n\n")
                
        self.windows_text.config(state=tk.DISABLED)
        
    def _display_office_results(self, office_data: Dict[str, str]):
        """Display Office key results"""
        self.office_text.config(state=tk.NORMAL)
        self.office_text.delete(1.0, tk.END)
        
        if not office_data:
            self.office_text.insert(tk.END, "No Microsoft Office product keys found.\n\n")
            self.office_text.insert(tk.END, "Possible reasons:\n")
            self.office_text.insert(tk.END, "- Office not installed\n")
            self.office_text.insert(tk.END, "- Click-to-Run installation (subscription)\n")
            self.office_text.insert(tk.END, "- Running without Administrator rights\n")
        else:
            for product, key in office_data.items():
                self.office_text.insert(tk.END, f"{product}:\n", "heading")
                self.office_text.insert(tk.END, f"{key}\n\n")
                
        self.office_text.config(state=tk.DISABLED)
        
    def _display_system_results(self, system_data: Dict[str, str]):
        """Display system information"""
        self.system_text.config(state=tk.NORMAL)
        self.system_text.delete(1.0, tk.END)
        
        if not system_data:
            self.system_text.insert(tk.END, "No system information available.\n")
        else:
            for key, value in system_data.items():
                self.system_text.insert(tk.END, f"{key}:\n", "heading")
                self.system_text.insert(tk.END, f"{value}\n\n")
                
        self.system_text.config(state=tk.DISABLED)
        
    def _clear_text_areas(self):
        """Clear all text areas"""
        for text_widget in [self.windows_text, self.office_text, self.system_text]:
            text_widget.config(state=tk.NORMAL)
            text_widget.delete(1.0, tk.END)
            text_widget.config(state=tk.DISABLED)
            
    def export_keys(self):
        """Export keys to a file"""
        if not hasattr(self, 'current_keys_data'):
            messagebox.showwarning("No Data", "Please scan for keys first.")
            return
            
        filename = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Export Product Keys",
            initialfile="Recovered_Keys_Report.txt"
        )
        
        if filename:
            success = self.recovery_engine.export_keys_to_file(filename, self.current_keys_data)
            if success:
                messagebox.showinfo("Export Successful", f"Product keys exported to:\n{filename}")
                self.status_var.set(f"Keys exported to: {filename}")
            else:
                messagebox.showerror("Export Failed", "Failed to export keys to file.")
                
    def clear_results(self):
        """Clear the results"""
        self._clear_text_areas()
        self._initialize_text_areas()
        self.status_var.set("Ready to scan for product keys...")
        if hasattr(self, 'current_keys_data'):
            del self.current_keys_data
            
    def show_error(self, message: str):
        """Show error message"""
        self.progress.stop()
        self.scan_button.config(state=tk.NORMAL)
        self.status_var.set("Scan failed")
        messagebox.showerror("Scan Error", message)
        
    def run(self):
        """Start the GUI application"""
        try:
            # Configure text tags for styling
            self.windows_text.tag_configure("heading", foreground="blue", font=("Consolas", 9, "bold"))
            self.office_text.tag_configure("heading", foreground="blue", font=("Consolas", 9, "bold"))
            self.system_text.tag_configure("heading", foreground="blue", font=("Consolas", 9, "bold"))
            
            self.root.mainloop()
        except Exception as e:
            logging.error(f"GUI error: {e}")
            messagebox.showerror("Fatal Error", f"The application encountered an error:\n{str(e)}")