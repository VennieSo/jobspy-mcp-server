import sys
from pathlib import Path

# Allow running directly with `python main.py` — no uv/pip install needed.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from jobspy_mcp_server.server import main  # noqa: E402

if __name__ == "__main__":
    main()
