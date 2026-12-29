# Day 9, Lecture 3: A workspace on every project: the migration

*FastAPI in 14 Days · Day 9 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Give every project a `workspace_id`, with a migration that handles the projects that already exist.

## Key ideas

- A NOT NULL column refuses old rows that hold NULL: clean them up in the migration first.
- Delete the rows that point at others first: tasks before projects.
- In SQL, test for NULL with `IS NULL`, never `= NULL`.
- `Mapped[int | None]` makes a nullable column; `Mapped[int]` a required one.
- `op.batch_alter_table` changes a SQLite table by copying it.

## Commands

```bash
mkdir -p practice/day-09/03-a-workspace-on-every-project
python practice/day-09/03-a-workspace-on-every-project/example_d09_l03_01.py
python practice/day-09/03-a-workspace-on-every-project/example_d09_l03_02.py
rm -f workbase.db && alembic upgrade head
alembic revision --autogenerate -m 'require a workspace on every project' --rev-id 0003
alembic upgrade head
python practice/day-09/03-a-workspace-on-every-project/is_null_bug.py
python practice/day-09/03-a-workspace-on-every-project/optional_bug.py
python practice/day-09/03-a-workspace-on-every-project/exercise_1_old_projects.py
PYTHONPATH=. python practice/day-09/03-a-workspace-on-every-project/check_nullable.py
```

## Examples

### `example_d09_l03_01.py`: a NOT NULL column refuses old rows that hold NULL

```python
# path: fastapi-in-14-days/practice/day-09/03-a-workspace-on-every-project/example_d09_l03_01.py
import sqlite3

connection = sqlite3.connect(":memory:")
connection.execute(
    "create table projects (id integer"
    " primary key, workspace_id integer)"
)
connection.execute(
    "insert into projects (workspace_id)"
    " values (null)"
)
connection.execute(
    "create table projects_new (id integer"
    " primary key,"
    " workspace_id integer not null)"
)

try:
    connection.execute(
        "insert into projects_new"
        " select * from projects"
    )
except sqlite3.IntegrityError as error:
    print(error)
```

Output:

```text
NOT NULL constraint failed: projects_new.workspace_id
```

Not null constraint failed. The old project has nothing to put there, so the database refuses the change. A migration can also change data: we delete those projects first.

### `example_d09_l03_02.py`: delete the rows that point at others first

```python
# path: fastapi-in-14-days/practice/day-09/03-a-workspace-on-every-project/example_d09_l03_02.py
import sqlite3

connection = sqlite3.connect(":memory:")
connection.execute("PRAGMA foreign_keys=ON")
connection.execute(
    "create table projects (id integer"
    " primary key, workspace_id integer)"
)
connection.execute(
    "create table tasks (id integer primary key,"
    " project_id integer"
    " references projects(id))"
)
connection.execute(
    "insert into projects (workspace_id)"
    " values (null)"
)
connection.execute(
    "insert into tasks (project_id) values (1)"
)

try:
    connection.execute(
        "delete from projects"
        " where workspace_id is null"
    )
except sqlite3.IntegrityError as error:
    print(error)
```

Output:

```text
FOREIGN KEY constraint failed
```

Foreign key constraint failed: a task still points at it. So the tasks go first, then the projects.

## Workbase: what this lecture adds

### `check_nullable.py`: inspects the workspace_id column

```python
# path: fastapi-in-14-days/practice/day-09/03-a-workspace-on-every-project/check_nullable.py
from sqlalchemy import inspect
from app.core.database import engine

columns = inspect(engine).get_columns("projects")

for column in columns:
    if column["name"] == "workspace_id":
        print([column["nullable"]])
```

### `app/models/project.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/project.py
from datetime import datetime
from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)
from app.core.database import Base

class Project(Base):
    """A project: a row of the projects table."""
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id")
    )
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = (
        mapped_column(String(500), default=None)
    )
    status: Mapped[str] = mapped_column(
        String(20), default="active"
    )
    internal_note: Mapped[str] = mapped_column(
        String(200), default="created via api"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    workspace: Mapped["Workspace"] = relationship(
        back_populates="projects"
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
```

### `alembic/versions/0003_require_a_workspace_on_every_project.py`: as it stands at the end of this lecture

```python
"""require a workspace on every project

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-29 13:25:59.017744

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # op.execute(sql) runs SQL inside the migration.
    op.execute(
        "DELETE FROM tasks WHERE project_id IN"
        " (SELECT id FROM projects"
        " WHERE workspace_id IS NULL)"
    )
    op.execute(
        "DELETE FROM projects"
        " WHERE workspace_id IS NULL"
    )
    # ### commands auto generated by Alembic - please adjust! ###
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.alter_column('workspace_id',
               existing_type=sa.INTEGER(),
               nullable=False)

    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    with op.batch_alter_table('projects', schema=None) as batch_op:
        batch_op.alter_column('workspace_id',
               existing_type=sa.INTEGER(),
               nullable=True)

    # ### end Alembic commands ###
```

## Validate

```bash
PYTHONPATH=. python practice/day-09/03-a-workspace-on-every-project/check_nullable.py
```

Expected:

```text
[False]
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| In SQL, test for NULL with IS NULL, never = NULL | `2` | `" where workspace_id = null"` | `# path: fastapi-in-14-days/practice/day-09/03-a-workspace-on-every-project/is_null_bug.py`<br>`" where workspace_id is null"` |
| Mapped[int | None] makes a nullable column | `False` | `workspace_id: Mapped[int \| None] = (` | `# path: fastapi-in-14-days/practice/day-09/03-a-workspace-on-every-project/optional_bug.py`<br>`workspace_id: Mapped[int] = (` |

## Exercise

**Delete the old projects** (`exercise_1_old_projects.py`)

- Given: a projects table with three projects, one without a workspace
- Task: delete the projects without a workspace and print how many remain
- Expected: `2` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-09/03-a-workspace-on-every-project/exercise_1_old_projects.py
import sqlite3

connection = sqlite3.connect(":memory:")
connection.execute(
    "create table projects (id integer"
    " primary key, workspace_id integer)"
)
connection.execute(
    "insert into projects (workspace_id)"
    " values (1), (null), (2)"
)
connection.execute(
    "delete from projects"
    " where workspace_id is null"
)
count = "select count(*) from projects"
print(connection.execute(count).fetchone()[0])
```

</details>

## Recap

1. **Why must the migration delete the old projects instead of leaving them?**
   The column can't become required while some rows hold null. The database would refuse.
2. **Why are the tasks deleted before the projects?**
   They point at the projects. With foreign keys on, deleting the projects first would fail.
3. **What would alembic upgrade head have done without those two lines, on a database with an old project?**
   Failed, with not null constraint failed.

## Try it

Run alembic downgrade minus one, run the check again, and see True. Then alembic upgrade head.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
