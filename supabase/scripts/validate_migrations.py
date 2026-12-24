from __future__ import annotations

from pathlib import Path

from pglast import parse_sql


ROOT = Path(__file__).resolve().parents[2]
SQL_DIRECTORIES = (ROOT / "supabase" / "migrations", ROOT / "supabase" / "tests")


def main() -> None:
    files = sorted(
        path
        for directory in SQL_DIRECTORIES
        if directory.exists()
        for path in directory.rglob("*.sql")
    )
    if not files:
        raise SystemExit("No Supabase SQL migrations or tests were found.")

    failures: list[str] = []
    for path in files:
        try:
            statements = parse_sql(path.read_text(encoding="utf-8"))
            print(f"OK {path.relative_to(ROOT)} ({len(statements)} statements)")
        except Exception as exc:  # pglast exposes parser exceptions from libpg_query
            failures.append(f"{path.relative_to(ROOT)}: {exc}")

    if failures:
        raise SystemExit("\n".join(failures))


if __name__ == "__main__":
    main()
