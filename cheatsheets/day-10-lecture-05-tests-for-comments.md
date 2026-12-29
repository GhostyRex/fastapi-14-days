# Day 10, Lecture 5: Tests for comments

*FastAPI in 14 Days · Day 10 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Test comments: who may post and read them, their order, and the author.

## Key ideas

- Compare a list of one field to check order: `[c["body"] for c in comments] == [...]`.
- A set ignores order: compare lists when order matters.
- An empty list equals `[]`, not `0`.
- The author comes from the token: a test sends another `author_id` and checks it was ignored.
- Outsiders get 404 for the task's comments.

## Commands

```bash
mkdir -p practice/day-10/05-tests-for-comments
python practice/day-10/05-tests-for-comments/example_d10_l05_01.py
python practice/day-10/05-tests-for-comments/set_bug.py
python practice/day-10/05-tests-for-comments/empty_bug.py
python practice/day-10/05-tests-for-comments/exercise_1_bodies.py
python -m pytest -q
```

## Examples

### `example_d10_l05_01.py`: compare a list of one field to check order

```python
# path: fastapi-in-14-days/practice/day-10/05-tests-for-comments/example_d10_l05_01.py
first = {"id": 1, "body": "First"}
second = {"id": 2, "body": "Second"}
comments = [first, second]
bodies = [comment["body"] for comment in comments]
print(bodies)
print(bodies == ["Second", "First"])
```

Output:

```text
['First', 'Second']
False
```

First and Second, then False. Same items, different order: the lists differ. A set would say they're equal.

## Workbase: what this lecture adds

### `tests/test_comments.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/tests/test_comments.py
from sqlalchemy import select
from app.models.comment import Comment

def _make_task(client, workspace_id):
    """Create a project and task; give its id."""
    project_id = client.post(
        f"/workspaces/{workspace_id}/projects",
        json={"name": "Alpha"},
    ).json()["id"]
    return client.post(
        f"/projects/{project_id}/tasks",
        json={"title": "One"},
    ).json()["id"]

def test_author_comes_from_the_token(
    auth_client, make_client, workspace_id
):
    bob = make_client("bob@example.com", "Bob")
    bob_id = bob.get("/users/me").json()["id"]
    auth_client.post(
        f"/workspaces/{workspace_id}/members",
        json={"email": "bob@example.com"},
    )
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = bob.post(
        f"/tasks/{task_id}/comments",
        json={
            "body": "Looks good",
            "author_id": 1,
        },
    )
    assert response.status_code == 201
    assert response.json()["author_id"] == bob_id
    assert response.json()["body"] == "Looks good"

def test_comments_are_listed_oldest_first(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/tasks/{task_id}/comments",
        json={"body": "First"},
    )
    auth_client.post(
        f"/tasks/{task_id}/comments",
        json={"body": "Second"},
    )
    response = auth_client.get(
        f"/tasks/{task_id}/comments"
    )
    assert [
        comment["body"]

        for comment in response.json()
    ] == ["First", "Second"]

def test_outsider_cannot_read_or_write_comments(
    auth_client, make_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    carol = make_client(
        "carol@example.com", "Carol"
    )
    assert (
        carol.get(
            f"/tasks/{task_id}/comments"
        ).status_code
        == 404
    )
    assert (
        carol.post(
            f"/tasks/{task_id}/comments",
            json={"body": "Hi"},
        ).status_code
        == 404
    )

def test_empty_comment_is_rejected(
    auth_client, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    response = auth_client.post(
        f"/tasks/{task_id}/comments",
        json={"body": ""},
    )
    assert response.status_code == 422

def test_comment_on_a_missing_task_is_404(
    auth_client,
):
    assert (
        auth_client.post(
            "/tasks/999/comments",
            json={"body": "Hi"},
        ).status_code
        == 404
    )

def test_deleting_a_task_deletes_its_comments(
    auth_client, db, workspace_id
):
    task_id = _make_task(
        auth_client, workspace_id
    )
    auth_client.post(
        f"/tasks/{task_id}/comments",
        json={"body": "Bye"},
    )
    assert (
        auth_client.delete(
            f"/tasks/{task_id}"
        ).status_code
        == 204
    )
    assert db.scalars(select(Comment)).all() == []
```

## Validate

```bash
python -m pytest -q
```

Expected:

```text
.........................................................                [100%]
57 passed in 3.87s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A set ignores order: compare lists | `exit code 0` | `bodies = {c["body"] for c in list_comments()}`<br>`assert bodies == {"First", "Second"}` | `# path: fastapi-in-14-days/practice/day-10/05-tests-for-comments/set_bug.py`<br>`bodies = [c["body"] for c in list_comments()]`<br>`assert bodies == ["First", "Second"]` |
| An empty list equals [], not 0 | `exit code 1` | `assert remaining_comments() == 0` | `# path: fastapi-in-14-days/practice/day-10/05-tests-for-comments/empty_bug.py`<br>`assert remaining_comments() == []` |

## Exercise

**Body rules** (`exercise_1_bodies.py`)

- Given: CommentCreate with a body of 1 to 2000 characters
- Task: write one parametrized test over an empty body, a, and 2001 letters x, checking which are valid, and run it
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-10/05-tests-for-comments/exercise_1_bodies.py
import pytest
from pydantic import BaseModel, Field
from pydantic import ValidationError

class CommentCreate(BaseModel):
    """What a client sends to comment."""
    body: str = Field(
        min_length=1, max_length=2000
    )

CASES = [("", False), ("a", True)]
CASES += [("x" * 2001, False)]

@pytest.mark.parametrize("body, valid", CASES)
def test_body(body, valid):
    try:
        CommentCreate(body=body)
        assert valid
    except ValidationError:
        assert not valid

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Which test proves a client can't pretend to be someone else?**
   Author comes from the token, not the body.
2. **Which test proves the cascade reaches comments?**
   Deleting a task deletes its comments.

## Try it

In create comment, set the author to one instead of the user's id, run the tests, and see which test notices. Then undo it.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
