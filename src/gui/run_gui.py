"""
Simple GUI launcher script
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.gui.main_window import run_gui

if __name__ == "__main__":
    run_gui()

