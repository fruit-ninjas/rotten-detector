from pathlib import Path

from alembic.config import Config

from alembic import command


def main() -> None:
    root = Path.cwd()
    if not (root / "alembic.ini").is_file():
        raise SystemExit("run this command from the rotten-detector directory")
    command.upgrade(Config(str(root / "alembic.ini")), "head")
    print("migrations applied")
