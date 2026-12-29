# Day 5, Lecture 2: The models and their relationships

*FastAPI in 14 Days · Day 5 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Add the users, workspaces, members and tasks models, linked by foreign keys and relationships.

## Key ideas

- `project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))` stores the link in the database.
- `relationship(back_populates="tasks")` lets Python follow it; `back_populates` names the attribute on the other class.
- `cascade="all, delete-orphan"` deletes the tasks with their project.
- Without a cascade, SQLAlchemy tries to keep the children and empty their foreign key.
- `unique=True` and `server_default` let the database enforce rules and fill in values.

## Commands

```bash
mkdir -p practice/day-05/02-models-and-relationships
python practice/day-05/02-models-and-relationships/example_d05_l02_01.py
python practice/day-05/02-models-and-relationships/example_d05_l02_02.py
python practice/day-05/02-models-and-relationships/populates_bug.py
python practice/day-05/02-models-and-relationships/cascade_bug.py
python practice/day-05/02-models-and-relationships/exercise_1_books.py
python -c 'import app.models; from app.core.database import Base; print(sorted(Base.metadata.tables))'
```

## Examples

### `example_d05_l02_01.py`: ForeignKey stores the link; relationship lets Python follow it

```python
# path: fastapi-in-14-days/practice/day-05/02-models-and-relationships/example_d05_l02_01.py
from sqlalchemy import ForeignKey, String
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column
from sqlalchemy.orm import relationship

class Base(DeclarativeBase):
    """The parent of every table model."""

class Project(Base):
    """A project, with its tasks."""
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String(50))
    # relationship() gives the linked rows as objects.
    # back_populates names the other side's attribute.
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project"
    )

class Task(Base):
    """A task, in one project."""
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id")
    )
    title: Mapped[str] = mapped_column(String(50))
    project: Mapped["Project"] = relationship(
        back_populates="tasks"
    )

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    plan = Task(title="Plan")
    build = Task(title="Build")
    alpha = Project(name="Alpha", tasks=[plan])
    alpha.tasks.append(build)
    session.add(alpha)
    session.commit()
    print([task.title for task in alpha.tasks])
    first = alpha.tasks[0]
    print(first.project.name, first.project_id)
```

Output:

```text
['Plan', 'Build']
Alpha 1
```

Plan and Build, then Alpha and one. We never set project id: the relationship filled it in when we saved. The foreign key is the column in the database; the relationship is how Python walks along it.

### `example_d05_l02_02.py`: cascade='all, delete-orphan' deletes the children with their parent

```python
# path: fastapi-in-14-days/practice/day-05/02-models-and-relationships/example_d05_l02_02.py
from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column
from sqlalchemy.orm import relationship
from sqlalchemy import func, select

class Base(DeclarativeBase):
    """The parent of every table model."""

class Project(Base):
    """A project, with its tasks."""
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project",
        # cascade="all, delete-orphan": the tasks go too.
        cascade="all, delete-orphan",
    )

class Task(Base):
    """A task, in one project."""
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id")
    )
    project: Mapped["Project"] = relationship(
        back_populates="tasks"
    )

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    project = Project(tasks=[Task(), Task()])
    session.add(project)
    session.commit()
    session.delete(project)
    session.commit()
    count = select(func.count()).select_from(Task)
    print(session.scalar(count))
```

Output:

```text
0
```

Zero. Deleting the project deleted its tasks too. Workbase's projects and workspaces work the same way.

## Workbase: what this lecture adds

### `app/models/user.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/user.py
from datetime import datetime
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)
from app.core.database import Base

class User(Base):
    """A user: a row of the users table."""
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    # unique=True: no two users share an email.
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True
    )
    full_name: Mapped[str] = mapped_column(
        String(100)
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255)
    )
    # server_default=func.now(): the database fills it in.
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    memberships: Mapped[list["Membership"]] = (
        relationship(
            back_populates="user",
            cascade="all, delete-orphan",
        )
    )
```

### `app/models/workspace.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/workspace.py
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

class Workspace(Base):
    """A workspace: a team's shared space."""
    __tablename__ = "workspaces"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String(100))
    created_by: Mapped[int | None] = (
        mapped_column(
            ForeignKey("users.id"), default=None
        )
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    memberships: Mapped[list["Membership"]] = (
        relationship(
            back_populates="workspace",
            cascade="all, delete-orphan",
        )
    )
    projects: Mapped[list["Project"]] = (
        relationship(
            back_populates="workspace",
            cascade="all, delete-orphan",
        )
    )
```

### `app/models/membership.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/membership.py
from sqlalchemy import (
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)
from app.core.database import Base

class Membership(Base):
    """A user's place in a workspace."""
    __tablename__ = "memberships"
    # __table_args__ adds table rules, like this one.
    __table_args__ = (
        UniqueConstraint(
            "user_id", "workspace_id"
        ),
    )
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id")
    )
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id")
    )
    role: Mapped[str] = mapped_column(
        String(20), default="member"
    )
    user: Mapped["User"] = relationship(
        back_populates="memberships"
    )
    workspace: Mapped["Workspace"] = relationship(
        back_populates="memberships"
    )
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
    workspace_id: Mapped[int | None] = (
        mapped_column(
            ForeignKey("workspaces.id"),
            default=None,
        )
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
    workspace: Mapped["Workspace | None"] = (
        relationship(back_populates="projects")
    )
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )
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
```

### `app/models/__init__.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/models/__init__.py
# Importing a model registers its table on Base.
from app.models.membership import Membership
from app.models.project import Project
from app.models.task import Task
from app.models.user import User
from app.models.workspace import Workspace
```

## Validate

```bash
python -c 'import app.models; from app.core.database import Base; print(sorted(Base.metadata.tables))'
```

Expected:

```text
['memberships', 'projects', 'tasks', 'users', 'workspaces']
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Back_populates names the attribute on the other class | `sqlalchemy.exc.InvalidRequestError: Mapper 'Mapper[Task(tasks)]' has no property 'projects` | `back_populates="projects"` | `# path: fastapi-in-14-days/practice/day-05/02-models-and-relationships/populates_bug.py`<br>`back_populates="project"` |
| Without a cascade, SQLAlchemy tries to keep the children and empty their foreign key | `(Background on this error at: https://sqlalche.me/e/21/gkpj)` |  | `# path: fastapi-in-14-days/practice/day-05/02-models-and-relationships/cascade_bug.py`<br>`cascade="all, delete-orphan",` |

## Exercise

**Authors and books** (`exercise_1_books.py`)

- Given: nothing yet
- Task: make Author and Book models linked both ways, save one author with three books, and print how many books the author has and the first book's author name
- Expected: `3 / Ada` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-05/02-models-and-relationships/exercise_1_books.py
from sqlalchemy import ForeignKey, String
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped
from sqlalchemy.orm import Session, mapped_column
from sqlalchemy.orm import relationship

class Base(DeclarativeBase):
    """The parent of every table model."""

class Author(Base):
    """An author, with their books."""
    __tablename__ = "authors"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    name: Mapped[str] = mapped_column(String(50))
    books: Mapped[list["Book"]] = relationship(
        back_populates="author"
    )

class Book(Base):
    """A book, by one author."""
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(
        primary_key=True
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("authors.id")
    )
    author: Mapped["Author"] = relationship(
        back_populates="books"
    )

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)

with Session(engine) as session:
    books = [Book(), Book(), Book()]
    ada = Author(name="Ada", books=books)
    session.add(ada)
    session.commit()
    print(len(ada.books))
    print(ada.books[0].author.name)
```

</details>

## Recap

1. **What's the difference between a ForeignKey and a relationship?**
   A ForeignKey is the column in the database that stores the link. A relationship lets Python follow it, as objects.
2. **What does cascade all, delete orphan on Project dot tasks do?**
   When a project is deleted, or a task is removed from its list, the tasks are deleted too.

## Try it

Find the one place where the many to many link between users and workspaces is stored. A hint: it has two foreign keys.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
