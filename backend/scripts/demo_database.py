"""Run from backend: python -m scripts.demo_database [--reset --confirm-demo-reset]."""
import argparse
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from app.services.case_store import database_path, initialize
from app.services.demo_seed import seed_demo


def main():
    parser = argparse.ArgumentParser(description="Create/reseed the local fictional ClinSure database.")
    parser.add_argument("--reset", action="store_true", help="Archive the configured database and create a fresh demo store. Stop the server first.")
    parser.add_argument("--confirm-demo-reset", action="store_true")
    args = parser.parse_args()
    path = database_path()
    if args.reset:
        if not args.confirm_demo_reset:
            parser.error("Reset requires --confirm-demo-reset. Stop the backend first.")
        if path.exists():
            # Archive only a recognizable ClinSure database, never an unrelated file.
            try:
                with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
                    tables={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if not {"screening_cases","audit_records","follow_ups"} <= tables:
                    parser.error("Configured file is not a ClinSure demo database; refusing to archive it.")
                if any(path.with_name(path.name+suffix).exists() for suffix in ("-wal","-shm","-journal")):
                    parser.error("Database sidecar exists. Stop all database users and checkpoint/close it before reset.")
            except sqlite3.Error:
                parser.error("Configured file is not a readable ClinSure database; refusing reset.")
            backup = path.with_name(path.name + ".backup-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
            path.rename(backup)
            print(f"Archived demo database to {backup}")
    initialize()
    print(f"Added {seed_demo()} fictional cases to {path}")


if __name__ == "__main__":
    main()
