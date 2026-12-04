"""Точка входа приложения оформления и выдачи патента (Тема №6)."""

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from solution.web.server import run_server


def main() -> None:
    parser = argparse.ArgumentParser(description="Информационная система «Патентатор» (Тема №6)")
    parser.add_argument("--host", default="127.0.0.1", help="Хост сервера")
    parser.add_argument("--port", type=int, default=8000, help="Порт сервера")
    parser.add_argument(
        "--db",
        default=str(Path(__file__).resolve().parent / "data" / "patentator.db"),
        help="Путь к файлу SQLite БД",
    )
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, db_path=args.db)


if __name__ == "__main__":
    main()
