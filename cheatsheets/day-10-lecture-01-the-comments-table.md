# Day 10, Lecture 1: The comments table

*FastAPI in 14 Days · Day 10 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Add comments on tasks: a model with a timestamp the database fills in, and a migration.

## Key ideas

- `cascade="all, delete-orphan"` on `Task.comments`: a comment goes with its task.
- `server_default=func.now()`: the database stamps the time.
- Without the cascade, SQLAlchemy tries to orphan the comments.
- `back_populates` names the attribute on the other side.
- `alembic revision --autogenerate` then `alembic upgrade head` creates the table.

## Commands

```bash
mkdir -p practice/day-10/01-the-comments-table
python practice/day-10/01-the-comments-table/example_d10_l01_01.py
python practice/day-10/01-the-comments-table/example_d10_l01_02.py
python practice/day-10/01-the-comments-table/cascade_bug.py
python practice/day-10/01-the-comments-table/pair_bug.py
PYTHONPATH=. python practice/day-10/01-the-comments-table/exercise_1_foreign_keys.py
rm -f workbase.db && alembic upgrade head
alembic revision --autogenerate -m 'create comments table' --rev-id 0004
alembic upgrade head
python -c 'from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))'
```

## Examples

### `example_d10_l01_01.py`: cascade='all, delete-orphan': a comment goes with its task

```python
# path: fastapi-in-14-days/practice/day-10/01-the-comments-table/example_d10_l01_01.py
from sqlalchemy import ForeignKey, create_engine
from sqlalchemy import func, select
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column
from sqlalchemy.orm import relationship

class Base(DeclarativeBase):
    """The parent of every table model."""

class Task(Base):
    """A task, with its comments."""
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    comments: Mapped[list["Comment"]] = (
        relationship(
            back_populates="task",
            cascade="all, delete-orphan",
        )
    )

class Comment(Base):
    """A comment, on one task."""
    __tablename__ = "comments"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id")
    )
    task: Mapped["Task"] = relationship(
        back_populates="comments"
    )
engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
session = Session(engine)
session.add(Task(comments=[Comment()]))
session.commit()
count = select(func.count()).select_from(Comment)
print(session.scalar(count))
session.delete(session.get(Task, 1))
session.commit()
print(session.scalar(count))
```

Output:

```text
1
0
```

One, then zero. The cascade tells SQLAlchemy that a task's comments belong to it, so deleting the task deletes them too.

### `example_d10_l01_02.py`: server_default=func.now(): the database stamps the time

```python
# path: fastapi-in-14-days/practice/day-10/01-the-comments-table/example_d10_l01_02.py
from datetime import datetime
from sqlalchemy import DateTime, func
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column

class Base(DeclarativeBase):
    """The parent of every table model."""

class Note(Base):
    """A note, stamped by the database."""
    __tablename__ = "notes"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
session = Session(engine)
note = Note()
session.add(note)
session.commit()
session.refresh(note)
print(type(note.created_at).__name__)
```

Output:

```text
datetime
```

datetime. We never set it: the database did, when the row was inserted. The client can't fake it either.

## Workbase: what this lecture adds

### `app/models/comment.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/comment.py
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

class Comment(Base):
    """A comment: a row of the comments table."""
    __tablename__ = "comments"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id")
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id")
    )
    body: Mapped[str] = mapped_column(
        String(2000)
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    task: Mapped["Task"] = relationship(
        back_populates="comments"
    )
    author: Mapped["User"] = relationship()
```

### `app/models/task.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/task.py
from datetime import date, datetime
from sqlalchemy import (
    Date,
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

class Task(Base):
    """A task: a row of the tasks table."""
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id")
    )
    title: Mapped[str] = mapped_column(
        String(200)
    )
    description: Mapped[str | None] = (
        mapped_column(String(2000), default=None)
    )
    status: Mapped[str] = mapped_column(
        String(20), default="todo"
    )
    priority: Mapped[str] = mapped_column(
        String(20), default="medium"
    )
    assignee_id: Mapped[int | None] = (
        mapped_column(
            ForeignKey("users.id"), default=None
        )
    )
    due_date: Mapped[date | None] = mapped_column(
        Date, default=None
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    project: Mapped["Project"] = relationship(
        back_populates="tasks"
    )
    comments: Mapped[list["Comment"]] = (
        relationship(
            back_populates="task",
            cascade="all, delete-orphan",
        )
    )
```

### `app/models/__init__.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/__init__.py
# Importing a model registers its table on Base.
from app.models.comment import Comment
from app.models.membership import Membership
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.models.workspace import Workspace
```

### `alembic/versions/0004_create_comments_table.py`: as it stands at the end of this lecture

```python
"""create comments table

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-29 13:26:32.485804

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table('comments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('task_id', sa.Integer(), nullable=False),
    sa.Column('author_id', sa.Integer(), nullable=False),
    sa.Column('body', sa.String(length=2000), nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['author_id'], ['users.id'], name=op.f('fk_comments_author_id_users')),
    sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], name=op.f('fk_comments_task_id_tasks')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_comments'))
    )
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_table('comments')
    # ### end Alembic commands ###
```

## Validate

```bash
python -c 'from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))'
```

Expected:

```text
['alembic_version', 'comments', 'memberships', 'projects', 'tasks', 'users', 'workspaces']
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Without the cascade, SQLAlchemy tries to orphan the comments | `(Background on this error at: https://sqlalche.me/e/21/gkpj)` |  | `# path: fastapi-in-14-days/practice/day-10/01-the-comments-table/cascade_bug.py`<br>`cascade="all, delete-orphan",` |
| Back_populates names the attribute on the other side | `sqlalchemy.exc.InvalidRequestError: Mapper 'Mapper[Task(tasks)]' has no property 'comment'` | `back_populates="comment"` | `# path: fastapi-in-14-days/practice/day-10/01-the-comments-table/pair_bug.py`<br>`back_populates="comments"` |

## Exercise

**Comment's foreign keys** (`exercise_1_foreign_keys.py`)

- Given: Workbase's Comment model
- Task: print the sorted targets of the comments table's foreign keys
- Expected: `['tasks.id', 'users.id']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-10/01-the-comments-table/exercise_1_foreign_keys.py
from app.models import Comment

# __table__.foreign_keys: the table's foreign keys.
keys = Comment.__table__.foreign_keys
print(sorted(key.target_fullname for key in keys))
```

</details>

## Recap

1. **Which two foreign keys does a comment have, and what does each point to?**
   task id points to tasks, and author id to users.
2. **What does cascade all, delete orphan on task dot comments do?**
   Deleting a task deletes its comments, and a comment removed from a task is deleted.

## Try it

Open the new migration file and find the two foreign key constraint entries.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
