# Day 6, Lecture 5: Tests for the Tasks API

*FastAPI in 14 Days · Day 6 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Test the tasks API, with one test that runs over several inputs.

## Key ideas

- `@pytest.mark.parametrize("status", [...])` runs one test once per input.
- parametrize's name must match the test's parameter.
- A helper such as `_make_task` should return exactly what its callers need.
- Test the error paths too: a missing project, a missing task, an invalid status.
- `python -m pytest -q` runs the whole suite.

## Commands

```bash
mkdir -p practice/day-06/05-tests-for-the-tasks-api
python practice/day-06/05-tests-for-the-tasks-api/example_d06_l05_01.py
python practice/day-06/05-tests-for-the-tasks-api/helper_bug.py
python practice/day-06/05-tests-for-the-tasks-api/param_name_bug.py
python practice/day-06/05-tests-for-the-tasks-api/exercise_1_params.py
python -m pytest -q
```

## Examples

### `example_d06_l05_01.py`: parametrize: one test, several inputs

```python
# path: fastapi-in-14-days/practice/day-06/05-tests-for-the-tasks-api/example_d06_l05_01.py
import pytest

ALLOWED = {"todo", "in_progress", "done"}
BAD = ["finished", "TODO", ""]

# parametrize(name, values) runs the test per value:
@pytest.mark.parametrize("status", BAD)
def test_unknown_status(status):
    assert status not in ALLOWED

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
...                                                                      [100%]
3 passed in 0.01s
exit code 0
```

Three passed, one per value, with exit code zero. When one fails, pytest shows which value broke it.

## Workbase: what this lecture adds

### `tests/test_projects.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_projects.py

def test_create_project(client):
    response = client.post(
        "/projects", json={"name": "Alpha"}
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "Alpha",
        "description": None,
        "status": "active",
    }

def test_response_hides_internal_fields(client):
    response = client.post(
        "/projects", json={"name": "Alpha"}
    )
    assert "internal_note" not in response.json()

def test_short_name_is_rejected(client):
    response = client.post(
        "/projects", json={"name": "ab"}
    )
    assert response.status_code == 422

def test_missing_project_returns_404(client):
    response = client.get("/projects/999")
    assert response.status_code == 404

def test_null_name_is_rejected_on_patch(client):
    project_id = client.post(
        "/projects", json={"name": "Alpha"}
    ).json()["id"]
    response = client.patch(
        f"/projects/{project_id}",
        json={"name": None},
    )
    assert response.status_code == 422
```

### `tests/test_tasks.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_tasks.py
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models.task import Task
from app.models.user import User

def _make_project(client, name="Alpha"):
    """Create a project; give its id."""
    return client.post(
        "/projects", json={"name": name}
    ).json()["id"]

def _make_task(client, title="Write spec"):
    """Create a task; give its id."""
    project_id = _make_project(client)
    return client.post(
        f"/projects/{project_id}/tasks",
        json={"title": title},
    ).json()["id"]

def test_created_task_appears_nested_in_project(
    client,
):
    project_id = _make_project(client)
    response = client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert response.status_code == 201
    project = client.get(
        f"/projects/{project_id}"
    ).json()
    assert [
        task["title"] for task in project["tasks"]
    ] == ["Write spec"]

def test_task_for_missing_project_returns_404(
    client,
):
    response = client.post(
        "/projects/999/tasks",
        json={"title": "Orphan"},
    )
    assert response.status_code == 404

def test_foreign_key_is_enforced(db):
    db.add(Task(project_id=999, title="Orphan"))

    with pytest.raises(IntegrityError):
        db.commit()

def test_deleting_a_project_deletes_its_tasks(
    client, db
):
    project_id = _make_project(client)
    client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Write spec"},
    )
    assert (
        client.delete(
            f"/projects/{project_id}"
        ).status_code
        == 204
    )
    assert db.scalars(select(Task)).all() == []

def test_list_tasks_for_a_project(client):
    project_id = _make_project(client)
    client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "One"},
    )
    client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "Two"},
    )
    response = client.get(
        f"/projects/{project_id}/tasks"
    )
    assert [
        task["title"] for task in response.json()
    ] == ["One", "Two"]

def test_update_changes_only_the_sent_fields(
    client,
):
    task_id = _make_task(client)
    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress"},
    )
    assert response.status_code == 200
    assert (
        response.json()["status"] == "in_progress"
    )
    assert (
        response.json()["title"] == "Write spec"
    )

def test_invalid_status_is_rejected(client):
    task_id = _make_task(client)
    response = client.patch(
        f"/tasks/{task_id}",
        json={"status": "finished"},
    )
    assert response.status_code == 422

def test_null_title_is_rejected(client):
    task_id = _make_task(client)
    response = client.patch(
        f"/tasks/{task_id}", json={"title": None}
    )
    assert response.status_code == 422

def test_missing_assignee_is_rejected(client):
    task_id = _make_task(client)
    response = client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": 999},
    )
    assert response.status_code == 422
    assert (
        response.json()["detail"]
        == "Assignee not found"
    )

def test_existing_user_can_be_assigned(
    client, db
):
    user = User(
        email="ana@example.com",
        full_name="Ana",
        hashed_password="x",
    )
    db.add(user)
    db.commit()
    task_id = _make_task(client)
    response = client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": user.id},
    )
    assert response.status_code == 200
    assert (
        response.json()["assignee_id"] == user.id
    )

def test_missing_task_returns_404(client):
    assert (
        client.get("/tasks/999").status_code
        == 404
    )

def test_delete_task(client):
    task_id = _make_task(client)
    assert (
        client.delete(
            f"/tasks/{task_id}"
        ).status_code
        == 204
    )
    assert (
        client.get(
            f"/tasks/{task_id}"
        ).status_code
        == 404
    )
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
..................                                                       [100%]
18 passed in 0.37s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A helper should return exactly what its callers need | `exit code 1` | `return client.post("/notes").json()` | `# path: fastapi-in-14-days/practice/day-06/05-tests-for-the-tasks-api/helper_bug.py`<br>`return client.post("/notes").json()["id"]` |
| Parametrize's name must match the test's parameter | `exit code 2` | `@pytest.mark.parametrize("value", ["", "x"])` | `# path: fastapi-in-14-days/practice/day-06/05-tests-for-the-tasks-api/param_name_bug.py`<br>`@pytest.mark.parametrize("text", ["", "x"])` |

## Exercise

**Short titles** (`exercise_1_params.py`)

- Given: a rule: a title needs 1 to 5 characters
- Task: write one parametrized test that checks 'a', 'abc' and 'abcde' are valid, and run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-06/05-tests-for-the-tasks-api/exercise_1_params.py
import pytest

VALID = ["a", "abc", "abcde"]

@pytest.mark.parametrize("title", VALID)
def test_valid_title(title):
    assert 1 <= len(title) <= 5

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Which tests would have caught the Day 3 null bug, and why didn't we have them?**
   The null name and null title tests. We only tested valid data and a few obvious mistakes, not null.
2. **Why does test existing user can be assigned use both client and db?**
   There's no API to create users yet, so the user is made directly in the database, and the API does the rest.

## Try it

Break check assignee on purpose, by making it return at once, run the tests, and see which ones fail. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
