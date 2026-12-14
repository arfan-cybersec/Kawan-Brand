import sys

import uvicorn

from app.core.config import Settings, configure_logging
from app.main import create_app


if __name__ == "__main__":
    configure_logging()
    try:
        settings = Settings.from_env()
    except ValueError as error:
        print(f"Konfigurasi tidak valid: {error}\nPeriksa berkas .env (lihat .env.example), lalu jalankan ulang.", file=sys.stderr)
        raise SystemExit(2)
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, access_log=False)
