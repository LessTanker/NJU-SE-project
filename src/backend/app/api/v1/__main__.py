import os
from pathlib import Path

import uvicorn

from .routes import create_app

if __name__ == "__main__":
    directory = Path(os.environ.get("MARKET_DATA_DIR", "/data"))
    directory.mkdir(parents=True, exist_ok=True)
    uvicorn.run(create_app(directory / "market.sqlite3"), host="0.0.0.0", port=8080)
