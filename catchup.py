"""Catch up: put known-good code in place of yours, as it stands at the end of a day.

Usage: python catchup.py N    (N is the day you want to have finished: 1 to 13)

Your own code is moved to backups/ first, so nothing is lost. Compare it with the restored files later,
to see where yours went wrong. Your .env keeps its values (any setting it lacks is added), and the database
is rebuilt from the restored migrations; your old database is kept in the same backup folder.
"""
import secrets
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAST_DAY = 13
# Everything the lessons build. These are moved to the backup folder, then restored from the snapshot.
CODE = ["app", "tests", "alembic", "alembic.ini", "pytest.ini", "requirements.txt", ".env.example", "scripts/dev-users.sh"]


def merge_env(backup):
    """Make .env hold exactly the settings in .env.example, keeping the student's own values.

    A setting the restored code does not know would be rejected at start-up, so it is left out.
    The old .env is copied to the backup folder first.
    """
    example = ROOT / ".env.example"
    env = ROOT / ".env"
    if not example.exists():
        return
    mine = {}
    if env.exists():
        shutil.copy2(env, backup / ".env")
        for line in env.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                mine[key.strip()] = value
    lines = []
    for line in example.read_text().splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            lines.append(line)
            continue
        key, value = line.split("=", 1)
        value = mine.get(key.strip(), value)
        if key.strip() == "SECRET_KEY" and value.startswith("change-me"):
            value = secrets.token_urlsafe(32)
        lines.append(f"{key}={value}")
    env.write_text("\n".join(lines) + "\n")
    print("  .env has exactly the settings this code needs (your values kept)")


def rebuild_database(backup):
    old = ROOT / "workbase.db"
    if old.exists():
        shutil.move(str(old), str(backup / "workbase.db"))
    if not (ROOT / "alembic.ini").exists():
        return
    python = ROOT / ".venv" / "bin" / "python"
    if not python.exists():
        print("  No .venv yet: run bash setup.sh, then: alembic upgrade head")
        return
    result = subprocess.run([str(python), "-m", "alembic", "upgrade", "head"], cwd=ROOT,
                            capture_output=True, text=True)
    if result.returncode != 0:
        print("  Could not build the database. Alembic said:\n" + result.stderr)
        return
    print("  Built a fresh workbase.db")


def main(argv):
    days = {str(n) for n in range(1, LAST_DAY + 1)}
    if len(argv) != 1 or argv[0].lstrip("0") not in days:
        print(f"Usage: python catchup.py N, where N is a finished day from 1 to {LAST_DAY}.")
        return 2
    day = int(argv[0])
    snapshot = ROOT / "catchup" / f"day-{day:02d}.zip"
    if not snapshot.exists():
        print(f"{snapshot.relative_to(ROOT)} is missing. Restore it with: git checkout -- catchup")
        return 1

    backup = ROOT / "backups" / f"before-catchup-{day:02d}-{time.strftime('%Y%m%d-%H%M%S')}"
    backup.mkdir(parents=True)
    for name in CODE:
        if (ROOT / name).exists():
            (backup / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(ROOT / name), str(backup / name))
    scripts = ROOT / "scripts"
    if scripts.is_dir() and not any(scripts.iterdir()):
        scripts.rmdir()

    with zipfile.ZipFile(snapshot) as archive:
        archive.extractall(ROOT)
    for script in (ROOT / "scripts").glob("*.sh"):
        script.chmod(0o755)

    print(f"Restored the code as it stands at the end of Day {day}.")
    merge_env(backup)
    rebuild_database(backup)
    print(f"  Your own code is in {backup.relative_to(ROOT)}")
    print()
    print(f"Next: save this as a commit, then start Day {day + 1}:")
    print(f'    git add -A && git commit -m "Catch up to the end of Day {day}"')
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
