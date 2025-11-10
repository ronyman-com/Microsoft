#!/usr/bin/env python3
"""
RecoverKeySoftware - Windows Product Key Recovery Tool
Improved version with better key recovery
"""

import sys
import os
import ctypes
import logging
import traceback
from pathlib import Path

# Add the current directory to Python path for installer compatibility
if getattr(sys, 'frozen', False):
    # Running as compiled executable
    APPLICATION_PATH = Path(sys.executable).parent
else:
    # Running as script
    APPLICATION_PATH = Path(__file__).parent

sys.path.insert(0, str(APPLICATION_PATH))

try:
    from gui import KeyRecoveryGUI
    from key_recovery import KeyRecoveryEngine
except ImportError as e:
    logging.error(f"Import error: {e}")
    input("Press Enter to exit...")
    sys.exit(1)

def is_admin():
    """Check if the program is running with administrator privileges"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def setup_logging():
    """Setup logging configuration with installer-compatible paths"""
    log_dir = APPLICATION_PATH / "logs"
    log_dir.mkdir(exist_ok=True)
    
    log_file = log_dir / "key_recovery.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

def recommend_admin():
    """Show UAC prompt recommendation if not running as admin"""
    if not is_admin():
        logging.warning("Not running as administrator. Some keys may not be recoverable.")
        
        # In compiled version, we can suggest restarting as admin
        if getattr(sys, 'frozen', False):
            try:
                import tkinter as tk
                from tkinter import messagebox
                
                root = tk.Tk()
                root.withdraw()  # Hide the main window
                
                result = messagebox.askyesno(
                    "Administrator Rights",
                    "For best results, it's recommended to run this application as Administrator.\n\n"
                    "Some product keys may not be recoverable without admin privileges.\n\n"
                    "Would you like to restart with Administrator privileges?",
                    icon=messagebox.WARNING
                )
                
                if result:
                    # Restart as admin
                    ctypes.windll.shell32.ShellExecuteW(
                        None, "runas", sys.executable, " ".join(sys.argv), None, 1
                    )
                    sys.exit(0)
                    
            except Exception as e:
                logging.error(f"Admin restart failed: {e}")

def main():
    """Main application entry point"""
    setup_logging()
    
    logging.info("RecoverKeySoftware started")
    
    # Check and recommend admin rights
    recommend_admin()
    
    try:
        # Initialize the recovery engine
        recovery_engine = KeyRecoveryEngine()
        
        # Launch the GUI
        app = KeyRecoveryGUI(recovery_engine)
        app.run()
        
    except Exception as e:
        logging.error(f"Application error: {e}")
        logging.error(traceback.format_exc())
        
        # Show error dialog in compiled version
        if getattr(sys, 'frozen', False):
            try:
                import tkinter as tk
                from tkinter import messagebox
                
                root = tk.Tk()
                root.withdraw()
                messagebox.showerror(
                    "Application Error",
                    f"The application encountered an error:\n\n{str(e)}\n\n"
                    "Please check the log file for details."
                )
            except:
                pass
                
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()