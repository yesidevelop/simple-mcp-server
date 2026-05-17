"""Delete and re-seed the demo SQLite database."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import ops_db  # noqa: E402


def main() -> None:
    if ops_db.DB_PATH.exists():
        ops_db.DB_PATH.unlink()
        print(f"Removed {ops_db.DB_PATH}")
    seeded = ops_db.seed_if_empty()
    print("Seeded demo data." if seeded else "Nothing to seed.")


if __name__ == "__main__":
    main()
