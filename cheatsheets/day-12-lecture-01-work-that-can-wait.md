# Day 12, Lecture 1: Work that can wait, and the activity table

*FastAPI in 14 Days · Day 12 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Run work after the response with `BackgroundTasks`, and add the activity table it will fill.

## Key ideas

- `background.add_task(function, arguments)`: the function runs after the response is sent.
- Pass the function and its arguments; don't call the function yourself.
- `index=True` adds a lookup table for one column: put it on the column you filter by.
- Background work must not need the request's session: it opens its own.
- The client doesn't wait for background work.

## Commands

```bash
mkdir -p practice/day-12/01-work-that-can-wait
python practice/day-12/01-work-that-can-wait/example_d12_l01_01.py
python practice/day-12/01-work-that-can-wait/example_d12_l01_02.py
python practice/day-12/01-work-that-can-wait/call_bug.py
python practice/day-12/01-work-that-can-wait/index_bug.py
python practice/day-12/01-work-that-can-wait/exercise_1_welcome.py
rm -f workbase.db && alembic upgrade head
alembic revision --autogenerate -m 'create activity log table' --rev-id 0005
alembic upgrade head
python -c 'from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))'
```

## Examples

### `example_d12_l01_01.py`: BackgroundTasks: the function runs after the response

```python
# path: fastapi-in-14-days/practice/day-12/01-work-that-can-wait/example_d12_l01_01.py
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
log = []

def write(entry: str) -> None:
    """Add an entry to the log."""
    log.append(entry)

# BackgroundTasks holds work for after the response:
@app.post("/tasks")
def create_task(background: BackgroundTasks):
    """Queue a log entry; answer at once."""
    # background.add_task(f, x) calls f(x) later.
    background.add_task(write, "task.created")
    return {"logged_so_far": len(log)}

print(TestClient(app).post("/tasks").json())
print(log)
```

Output:

```text
{'logged_so_far': 0}
['task.created']
```

Logged so far zero, then the entry. The response was built before the write happened. add task takes the function and its arguments, and calls it later.

### `example_d12_l01_02.py`: index=True: a lookup table for one column

```python
# path: fastapi-in-14-days/practice/day-12/01-work-that-can-wait/example_d12_l01_02.py
from sqlalchemy import Column, Integer
from sqlalchemy import MetaData, Table

metadata = MetaData()
activity = Table(
    "activity_log",
    metadata,
    Column("id", Integer, primary_key=True),
    # index=True builds a fast lookup for this column.
    Column("workspace_id", Integer, index=True),
)
print([index.name for index in activity.indexes])
```

Output:

```text
['ix_activity_log_workspace_id']
```

ix, activity log, workspace id: an index, like the one at the back of a book. Finding a workspace's entries doesn't mean reading the whole table.

## Workbase: what this lecture adds

### `app/models/activity_log.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/activity_log.py
from datetime import datetime
from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class ActivityLog(Base):
    """One thing that happened in a workspace."""
    __tablename__ = "activity_log"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id"), index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id")
    )
    action: Mapped[str] = mapped_column(
        String(50)
    )
    detail: Mapped[str | None] = mapped_column(
        String(200), default=None
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
```

### `app/models/__init__.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/__init__.py
# Importing a model registers its table on Base.
from app.models.activity_log import ActivityLog
from app.models.comment import Comment
from app.models.membership import Membership
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.models.workspace import Workspace
```

### `alembic/versions/0005_create_activity_log_table.py`: as it stands at the end of this lecture

```python
"""create activity log table

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-29 13:28:34.504610

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table('activity_log',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('workspace_id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('action', sa.String(length=50), nullable=False),
    sa.Column('detail', sa.String(length=200), nullable=True),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_activity_log_user_id_users')),
    sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], name=op.f('fk_activity_log_workspace_id_workspaces')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_activity_log'))
    )
    with op.batch_alter_table('activity_log', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_activity_log_workspace_id'), ['workspace_id'], unique=False)

    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # ### commands auto generated by Alembic - please adjust! ###
    with op.batch_alter_table('activity_log', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_activity_log_workspace_id'))

    op.drop_table('activity_log')
    # ### end Alembic commands ###
```

## Validate

```bash
python -c 'from sqlalchemy import inspect; from app.core.database import engine; print(sorted(inspect(engine).get_table_names()))'
```

Expected:

```text
['activity_log', 'alembic_version', 'comments', 'memberships', 'projects', 'tasks', 'users', 'workspaces']
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Add_task(function, arguments): don't call the function yourself | `TypeError: the first argument must be callable` | `background.add_task(write("task.created"))` | `# path: fastapi-in-14-days/practice/day-12/01-work-that-can-wait/call_bug.py`<br>`background.add_task(write, "task.created")` |
| Index=True on the column you filter by | `0` | `Column("workspace_id", Integer),` | `# path: fastapi-in-14-days/practice/day-12/01-work-that-can-wait/index_bug.py`<br>`Column("workspace_id", Integer, index=True),` |

## Exercise

**A welcome email** (`exercise_1_welcome.py`)

- Given: a signup route
- Task: queue a welcome message for the new user's email in the background, and print the response, then the list of sent messages
- Expected: `{'status': 'registered'} / ['welcome ana@example.com']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-12/01-work-that-can-wait/exercise_1_welcome.py
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()
sent = []

def send_welcome(email: str) -> None:
    """Send a welcome message to email."""
    sent.append(f"welcome {email}")

@app.post("/signup/{email}")
def signup(
    email: str, background: BackgroundTasks
):
    """Sign up, and welcome them later."""
    background.add_task(send_welcome, email)
    return {"status": "registered"}

client = TestClient(app)
response = client.post("/signup/ana@example.com")
print(response.json())
print(sent)
```

</details>

## Recap

1. **Why doesn't the client need to wait for an activity entry to be written?**
   It doesn't change the answer. The client only needs to know the task was saved.
2. **Name one job that doesn't belong in a background task.**
   Anything long, or that must survive a restart or be retried, like sending invoices. That needs a queue.

## Try it

Open the migration and find the index it creates on workspace id.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
