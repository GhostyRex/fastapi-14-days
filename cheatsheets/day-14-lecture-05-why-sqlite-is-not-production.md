# Day 14, Lecture 5: Why SQLite is not our production database

*FastAPI in 14 Days · Day 14 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Know where SQLite stops being enough, and why the next course moves Workbase to PostgreSQL.

## Key ideas

- SQLite allows one writer at a time: a second writer waits, then fails with `database is locked`.
- The database is a file on one machine: two copies of the app can't share it safely.
- No network: the app and the database can't be separate services.
- The engine must use the setting `DATABASE_URL`, never a hard-coded URL.
- SQLite-only options such as `check_same_thread` are only for SQLite URLs.

## Commands

```bash
mkdir -p practice/day-14/05-why-sqlite-is-not-production
python practice/day-14/05-why-sqlite-is-not-production/example_d14_l05_01.py
rm -f demo.db
python practice/day-14/05-why-sqlite-is-not-production/url_bug.py
python practice/day-14/05-why-sqlite-is-not-production/args_bug.py
python practice/day-14/05-why-sqlite-is-not-production/exercise_1_container_settings.py
python -m pytest -q
```

## Examples

### `example_d14_l05_01.py`: SQLite allows one writer at a time

```python
# path: fastapi-in-14-days/practice/day-14/05-why-sqlite-is-not-production/example_d14_l05_01.py
import sqlite3

# timeout=1: wait at most a second for a lock.
a = sqlite3.connect("demo.db", timeout=1)
b = sqlite3.connect("demo.db", timeout=1)
a.execute("create table if not exists t (x)")
a.commit()

# "begin immediate" takes the write lock now.
a.execute("begin immediate")
a.execute("insert into t values (1)")

try:
    b.execute("insert into t values (2)")
except sqlite3.OperationalError as error:
    print(error)
a.rollback()
```

Output:

```text
database is locked
```

Database is locked, after a second of waiting. Under many users, writes queue up, and some fail like this.

## Validate

```bash
python -m pytest -q
```

Expected:

```text
........................................................................ [ 71%]
.............................                                            [100%]
101 passed in 4.54s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The engine must use the setting, never a hard-coded URL | `sqlite:///./workbase.db` | `engine = create_engine("sqlite:///./workbase.db")` | `# path: fastapi-in-14-days/practice/day-14/05-why-sqlite-is-not-production/url_bug.py`<br>`engine = create_engine(settings.database_url)` |
| SQLite-only options only for SQLite | `{'check_same_thread': False}` |  | `# path: fastapi-in-14-days/practice/day-14/05-why-sqlite-is-not-production/args_bug.py`<br>`if not url.startswith("sqlite"):`<br>`return {}` |

## Exercise

**Setting names** (`exercise_1_container_settings.py`)

- Given: the text of an .env.example
- Task: print the names of the settings it lists, which a container must provide
- Expected: `['DATABASE_URL', 'SECRET_KEY', 'LOG_LEVEL']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-14/05-why-sqlite-is-not-production/exercise_1_container_settings.py
env_example = (
    "DATABASE_URL=sqlite:///./workbase.db\n"
    "SECRET_KEY=change-me\nLOG_LEVEL=INFO"
)
lines = env_example.splitlines()
pairs = [x for x in lines if "=" in x]
print([x.split("=")[0] for x in pairs])
```

</details>

## Recap

1. **Name two things that break if you run two copies of the app on one SQLite file.**
   Writes collide, with database is locked, and the file can't be shared safely between machines.
2. **Which earlier decision makes the PostgreSQL switch small?**
   The database URL is a setting.

## Try it

List three things your project would need from outside a container. Hint: look at .env.example.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
