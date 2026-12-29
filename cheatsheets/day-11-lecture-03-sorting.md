# Day 11, Lecture 3: Sorting

*FastAPI in 14 Days · Day 11 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Sort tasks by an allowed field, ascending or descending, with undated tasks last.

## Key ideas

- A `TaskSort` enum lists the allowed values, including the minus sign: `due_date`, `-due_date`.
- `.nulls_last()` puts tasks without a date last.
- `order_by(*columns)` unpacks a tuple of columns.
- Add the id as a last sort column, so pages are stable.
- A sort that isn't allowed is a 422.

## Commands

```bash
mkdir -p practice/day-11/03-sorting
python practice/day-11/03-sorting/example_d11_l03_01.py
python practice/day-11/03-sorting/example_d11_l03_02.py
python practice/day-11/03-sorting/star_bug.py
python practice/day-11/03-sorting/nulls_bug.py
python practice/day-11/03-sorting/exercise_1_sort.py
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
source scripts/dev-users.sh && seed_tasks
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?sort=due_date'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?sort=-due_date'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?sort=-created_at'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo&sort=due_date&limit=2&offset=0'
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo&sort=due_date&limit=2&offset=2'
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?sort=title' | tail -1
```

## Examples

### `example_d11_l03_01.py`: nulls_last(): tasks without a date go last

```python
# path: fastapi-in-14-days/practice/day-11/03-sorting/example_d11_l03_01.py
from sqlalchemy import Column, Integer, String
from sqlalchemy import MetaData, Table, insert
from sqlalchemy import create_engine, select

metadata = MetaData()
tasks = Table(
    "tasks",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("title", String),
    Column("status", String),
    Column("due_date", String),
)
engine = create_engine("sqlite://")
metadata.create_all(engine)
connection = engine.connect()
dated = {"title": "Dated"}
dated["due_date"] = "2030-01-01"
undated = {"title": "Undated", "due_date": None}
connection.execute(insert(tasks), [dated])
connection.execute(insert(tasks), [undated])

def titles(order) -> list:
    """The titles, in that order."""
    query = select(tasks.c.title).order_by(order)
    rows = connection.execute(query)
    return rows.scalars().all()

due = tasks.c.due_date
print(titles(due.asc()))

# .nulls_last(): rows with no value come last.
print(titles(due.asc().nulls_last()))
```

Output:

```text
['Undated', 'Dated']
['Dated', 'Undated']
```

Undated, then Dated: plain ascending puts the missing date first, because SQLite treats null as the smallest value. With nulls last, Dated comes first. Soonest first shouldn't start with tasks that have no date at all.

### `example_d11_l03_02.py`: a sort enum: allowed values, including the minus sign

```python
# path: fastapi-in-14-days/practice/day-11/03-sorting/example_d11_l03_02.py
from enum import StrEnum

class TaskSort(StrEnum):
    """The orders tasks can be listed in."""
    due_date = "due_date"
    due_date_desc = "-due_date"

# repr(x): how x looks in code.
print(repr(TaskSort("-due_date")))

try:
    TaskSort("title")
except ValueError as error:
    print(error)
```

Output:

```text
<TaskSort.due_date_desc: '-due_date'>
'title' is not a valid TaskSort
```

The due date descending member, then: title is not a valid TaskSort. In a query parameter, that's a four twenty two, never a guess.

## Workbase: what this lecture adds

### `app/task_filters.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/task_filters.py
from dataclasses import dataclass
from enum import StrEnum
from typing import Annotated
from fastapi import Depends, Query
from sqlalchemy import Select
from app.models.task import Task
from app.schemas.task import (
    TaskPriority,
    TaskStatus,
)

class TaskSort(StrEnum):
    """The orders tasks can be listed in."""
    created_at = "created_at"
    created_at_desc = "-created_at"
    due_date = "due_date"
    due_date_desc = "-due_date"
SORT_ORDER = {
    TaskSort.created_at: (
        Task.created_at.asc(),
        Task.id.asc(),
    ),
    TaskSort.created_at_desc: (
        Task.created_at.desc(),
        Task.id.desc(),
    ),
    TaskSort.due_date: (
        Task.due_date.asc().nulls_last(),
        Task.id.asc(),
    ),
    TaskSort.due_date_desc: (
        Task.due_date.desc().nulls_last(),
        Task.id.desc(),
    ),
}

@dataclass
class TaskFilters:
    """Which tasks to list, and in what order."""
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: int | None = None
    q: str | None = None
    sort: TaskSort = TaskSort.created_at

    def apply(self, query: Select) -> Select:
        """Narrow and order the query."""

        if self.status is not None:
            query = query.where(
                Task.status == self.status
            )

        if self.priority is not None:
            query = query.where(
                Task.priority == self.priority
            )

        if self.assignee_id is not None:
            query = query.where(
                Task.assignee_id
                == self.assignee_id
            )

        if self.q is not None:
            # icontains(s): holds s, in any case.
            query = query.where(
                Task.title.icontains(
                    self.q, autoescape=True
                )
            )
        # *pair passes each item as its own argument.
        return query.order_by(
            *SORT_ORDER[self.sort]
        )

def get_task_filters(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    q: Annotated[
        str | None,
        Query(min_length=1, max_length=100),
    ] = None,
    sort: TaskSort = TaskSort.created_at,
) -> TaskFilters:
    """The filters from the query string."""
    return TaskFilters(
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        q=q,
        sort=sort,
    )
TaskFiltersDep = Annotated[
    TaskFilters, Depends(get_task_filters)
]
```

## Validate

```bash
source scripts/dev-users.sh && seed_tasks
```

Expected:

```text

```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?sort=due_date'
```

Expected:

```text
total=4 titles=Fix login bug,Review login page,Write spec,Deploy
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?sort=-due_date'
```

Expected:

```text
total=4 titles=Write spec,Review login page,Fix login bug,Deploy
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?sort=-created_at'
```

Expected:

```text
total=4 titles=Review login page,Deploy,Fix login bug,Write spec
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo&sort=due_date&limit=2&offset=0'
```

Expected:

```text
total=3 titles=Fix login bug,Review login page
```

```bash
source scripts/dev-users.sh && page_summary $ANA '/projects/1/tasks?status=todo&sort=due_date&limit=2&offset=2'
```

Expected:

```text
total=3 titles=Write spec
```

```bash
source scripts/dev-users.sh && call $ANA GET '/projects/1/tasks?sort=title' | tail -1
```

Expected:

```text
422
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Order_by(*columns): unpack the tuple | `sqlalchemy.exc.ArgumentError: ORDER BY expression expected, got (<sqlalchemy.sql.elements.` | `query = select(tasks).order_by(ORDER)` | `# path: fastapi-in-14-days/practice/day-11/03-sorting/star_bug.py`<br>`query = select(tasks).order_by(*ORDER)` |
| Tasks without a date go last: nulls_last() | `Deploy` | `due.asc(),` | `# path: fastapi-in-14-days/practice/day-11/03-sorting/nulls_bug.py`<br>`due.asc().nulls_last(),` |

## Exercise

**Soonest first** (`exercise_1_sort.py`)

- Given: three tasks, one without a due date
- Task: sort them by due date, missing dates last, then by id, and print the titles
- Expected: `['Fix login bug', 'Write spec', 'Deploy']` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-11/03-sorting/exercise_1_sort.py
spec = {"id": 1, "title": "Write spec"}

# d |= other adds other's keys and values to d.
spec |= {"status": "todo", "priority": "high"}
spec["due"] = "2030-03-01"
fix = {"id": 2, "title": "Fix login bug"}
fix |= {"status": "todo", "priority": "medium"}
fix["due"] = "2030-01-01"
deploy = {"id": 3, "title": "Deploy"}
deploy |= {"status": "done", "priority": "high"}
deploy["due"] = None
tasks = [spec, fix, deploy]

def key(t):
    """Undated last, then by date, then by id."""
    undated = t["due"] is None
    return (undated, t["due"] or "", t["id"])

ordered = sorted(tasks, key=key)
print([t["title"] for t in ordered])
```

</details>

## Recap

1. **Why do tasks without a due date go last in both directions?**
   Soonest first or latest first, a task with no date isn't really either. Last keeps them out of the way.
2. **What goes wrong with paging if two tasks tie and there's no tie-breaker?**
   The database may order them differently on each request, so one can appear on two pages, or none.
3. **Why is sort an enum and not a free string?**
   Only known sorts are allowed. A typo is a four twenty two.

## Try it

Sort by due date with limit one, then offset one, two, and three. You walk the whole list in order.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
