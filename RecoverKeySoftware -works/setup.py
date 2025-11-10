# setup.py
from cx_Freeze import setup, Executable
import sys
import os

# Import version info
try:
    import version_info
except ImportError:
    # Fallback version info if module doesn't exist
    class version_info:
        version = "1.0.0"
        product_name = "RecoverKeySoftware"
        description = "Windows Product Key Recovery Tool"
        author = "Rony MAN"
        copyright = "Copyright (C) 2025 Amatak Holdings Pty Ltd."

# GUI applications require a different base on Windows
base = None
if sys.platform == "win32":
    base = "Win32GUI"

# Dependencies are automatically detected, but some might need to be added
build_exe_options = {
    "packages": ["tkinter", "os", "sys", "winreg", "ctypes", "logging", "subprocess", "struct", "hashlib", "threading", "datetime"],
    "include_files": [],
    "excludes": ["tkinter.test", "test", "unittest"],
    "optimize": 2,
}

# Corrected Executable configuration - removed invalid parameters
executables = [
    Executable(
        "main.py",
        base=base,
        target_name="RecoverKeySoftware.exe",
        icon="icons/app_icon.ico" if os.path.exists("icons/app_icon.ico") else None,
    )
]

setup(
    name=version_info.product_name,
    version=version_info.version,
    description=version_info.description,
    author=version_info.author,
    options={"build_exe": build_exe_options},
    executables=executables
)