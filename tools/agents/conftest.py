"""Put the repository root on sys.path so the tests import tools.agents from any directory."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
