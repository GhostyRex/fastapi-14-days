# Day 11, Lecture 4: Tests for lists

*FastAPI in 14 Days · Day 11 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Test pages, filters and sorts against a known dataset with exact expected lists.

## Key ideas

- A known dataset and exact expected lists make a list test precise.
- Loop over the envelope's `items`, not the envelope.
- The page size is `len(page["items"])`; `total` is every match.
- Test the edges: an offset past the end, the cap on `limit`, an empty filter result.
- Old tests that read a plain list now read `response.json()["items"]`.

## Commands

```bash
mkdir -p practice/day-11/04-tests-for-lists
python practice/day-11/04-tests-for-lists/example_d11_l04_01.py
python practice/day-11/04-tests-for-lists/envelope_bug.py
python practice/day-11/04-tests-for-lists/len_bug.py
python practice/day-11/04-tests-for-lists/exercise_1_slices.py
python -m pytest -q
```

## Examples

### `example_d11_l04_01.py`: a known dataset, and exact expected lists

```python
# path: fastapi-in-14-days/practice/day-11/04-tests-for-lists/example_d11_l04_01.py
import pytest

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

def titles(status: str) -> list:
    """The titles of tasks with that status."""
    found = []

    for t in tasks:
        if t["status"] == status:
            found.append(t["title"])
    return found

TODO = ["Write spec", "Fix login bug"]
CASES = [("todo", TODO), ("done", ["Deploy"])]

@pytest.mark.parametrize("status, want", CASES)
def test_status(status, want):
    assert titles(status) == want

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    flags += ["-W", "ignore"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
..                                                                       [100%]
2 passed in 0.01s
exit code 0
```

Two passed. Each case names the exact titles, in order, so a missing, extra, or misplaced task fails it.

## Workbase: what this lecture adds

### `tests/test_task_queries.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_task_queries.py
import pytest

TASKS = [
    {
        "title": "Write spec",
        "priority": "high",
        "due_date": "2030-03-01",
    },
    {
        "title": "Fix login bug",
        "due_date": "2030-01-01",
    },
    {
        "title": "Deploy",
        "status": "done",
        "priority": "high",
    },
    {
        "title": "Review login page",
        "priority": "low",
        "due_date": "2030-02-01",
    },
]

@pytest.fixture
def project_id(auth_client, workspace_id):
    """A project with the four TASKS."""
    project = auth_client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Alpha"},
    )
    project_id = project.json()["id"]

    for task in TASKS:
        auth_client.post(
            f"/projects/{project_id}/tasks",
            json=task,
        )
    return project_id

def _titles(response):
    """The titles on a page, in order."""
    return [
        task["title"]

        for task in response.json()["items"]
    ]

def test_pages_report_the_total(
    auth_client, project_id
):
    page = auth_client.get(
        f"/projects/{project_id}/tasks?limit=2"
    ).json()
    assert len(page["items"]) == 2
    assert (
        page["total"],
        page["limit"],
        page["offset"],
    ) == (4, 2, 0)

def test_offset_skips_items(
    auth_client, project_id
):
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(
        f"{url}?limit=2&offset=2"
    )
    assert _titles(response) == [
        "Deploy",
        "Review login page",
    ]

def test_limit_and_offset_are_bounded(
    auth_client, project_id
):
    url = f"/projects/{project_id}/tasks"
    assert (
        auth_client.get(
            f"{url}?limit=0"
        ).status_code
        == 422
    )
    assert (
        auth_client.get(
            f"{url}?limit=101"
        ).status_code
        == 422
    )
    assert (
        auth_client.get(
            f"{url}?offset=-1"
        ).status_code
        == 422
    )

def test_filter_by_status(
    auth_client, project_id
):
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(
        f"{url}?status=todo"
    )
    assert response.json()["total"] == 3

def test_filter_by_priority(
    auth_client, project_id
):
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(
        f"{url}?priority=high"
    )
    assert _titles(response) == [
        "Write spec",
        "Deploy",
    ]

def test_filters_combine(auth_client, project_id):
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(
        f"{url}?status=todo&priority=high"
    )
    assert _titles(response) == ["Write spec"]

def test_search_ignores_case(
    auth_client, project_id
):
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(f"{url}?q=LOGIN")
    assert _titles(response) == [
        "Fix login bug",
        "Review login page",
    ]

def test_filter_by_assignee(
    auth_client,
    make_client,
    workspace_id,
    project_id,
):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": "bob@example.com"},
    )
    auth_client.patch(
        "/tasks/3", json={"assignee_id": bob_id}
    )
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(
        f"{url}?assignee_id={bob_id}"
    )
    assert _titles(response) == ["Deploy"]

def test_sort_by_due_date_puts_missing_dates_last(
    auth_client, project_id
):
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(
        f"{url}?sort=due_date"
    )
    assert _titles(response) == [
        "Fix login bug",
        "Review login page",
        "Write spec",
        "Deploy",
    ]

def test_sort_descending(auth_client, project_id):
    url = f"/projects/{project_id}/tasks"
    response = auth_client.get(
        f"{url}?sort=-due_date"
    )
    assert _titles(response) == [
        "Write spec",
        "Review login page",
        "Fix login bug",
        "Deploy",
    ]

def test_unknown_sort_and_status_are_rejected(
    auth_client, project_id
):
    url = f"/projects/{project_id}/tasks"
    assert (
        auth_client.get(
            f"{url}?sort=title"
        ).status_code
        == 422
    )
    assert (
        auth_client.get(
            f"{url}?status=finished"
        ).status_code
        == 422
    )
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
....................................................................     [100%]
68 passed in 4.75s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Loop over the envelope's items, not the envelope | `exit code 1` | `items = response` | `# path: fastapi-in-14-days/practice/day-11/04-tests-for-lists/envelope_bug.py`<br>`items = response["items"]` |
| The page size is len(page['items']) | `exit code 1` | `assert len(page) == 2` | `# path: fastapi-in-14-days/practice/day-11/04-tests-for-lists/len_bug.py`<br>`assert len(page["items"]) == 2` |

## Exercise

**Limit and offset** (`exercise_1_slices.py`)

- Given: the list T1 to T5
- Task: write one parametrized test over (limit, offset, expected) for (2, 0), (2, 4), and (2, 100), and run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-11/04-tests-for-lists/exercise_1_slices.py
import pytest

tasks = ["T1", "T2", "T3", "T4", "T5"]
CASES = [(2, 0, ["T1", "T2"]), (2, 4, ["T5"])]
CASES += [(2, 100, [])]
ARGS = "limit, offset, want"

@pytest.mark.parametrize(ARGS, CASES)
def test_page(limit, offset, want):
    assert tasks[offset:offset + limit] == want

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Why does test offset skips items expect exactly those two titles?**
   The dataset is known, ordered by creation: offset two skips the first two, leaving Deploy and Review login page.
2. **Which test would fail if the sort had no tie-breaker and two tasks shared a due date?**
   The sort tests, whenever the database returned the tied tasks the other way round.

## Try it

In TaskFilters apply, delete the priority filter lines, run the tests, and see which tests notice. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
