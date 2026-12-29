# Module 00, Lecture 01: Course overview

*FastAPI in 14 Days · Module 00 · Watch the lecture, then keep this sheet for the route ahead.*

Over 14 days you build **Workbase**, a project and task management API, from an almost empty folder to a tested,
documented backend: about 23 endpoints and more than 100 tests.

## Key ideas

- One project for the whole course. Every lesson adds a piece to Workbase.
- HTTP: a request is a method, a path, sometimes a token and a body. A response is a status code and usually JSON.
- Methods: `GET` reads, `POST` creates, `PATCH` changes, `DELETE` removes.
- Status codes by first digit: `2xx` worked, `4xx` the request was wrong (`401` not logged in, `403` not allowed,
  `404` not found, `422` invalid data), `5xx` the server broke.
- You need a bash terminal with Python 3.13 or newer, Git and curl. On Windows, that's WSL.

## How every lecture works

- You type every line, a few at a time, and predict each output before you run it.
- Every lecture plants real bugs: run them, read the error, fix them.
- Every lecture ends with **Validate** (a command and its exact output), **Recap** (questions) and **Try it** (a short
  variation).
- Every day ends with working code. Git is only for downloading the starter: you never commit or push.

## Your daily routine

```bash
bash setup.sh                       # once
source .venv/bin/activate           # in every new terminal
which python                        # ends in .venv/bin/python
python catchup.py N                 # stuck? known-good code as at the end of day N
```

## The 14 days

| Days | What you build |
|---|---|
| 1 to 3 | The API: setup and configuration, routes and parameters, validation and first tests |
| 4 to 6 | A real database: SQLite, SQLAlchemy and Alembic, models and relationships, the tasks API |
| 7 to 9 | Users: registration and passwords, login with JWT, workspaces and roles |
| 10 to 14 | Polish: comments and one error format, filtering and pages, background work, logging and CORS, testing, docs and the final check |

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
