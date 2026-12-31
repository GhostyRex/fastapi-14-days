# Day 13, Lecture 2: Reading a coverage report

*FastAPI in 14 Days · Day 13 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Read a coverage report: which lines ran, and which never did.

## Key ideas

- `python -m pytest --cov=app --cov-report=term-missing` lists the lines no test ran.
- Covered is not tested: a line that runs without an `assert` proves nothing.
- An untested branch hides its bugs: test every branch.
- Read `Missing` as line numbers to open, not as a score to chase.
- Coverage measures the tests, not the code.

## Commands

```bash
mkdir -p practice/day-13/02-reading-coverage
pip show pytest-cov | grep Version
python -m pytest -q -p no:cacheprovider practice/day-13/02-reading-coverage/test_grading.py --cov=grading --cov-report=term-missing
python -m pytest -q --cov=app --cov-report=term-missing
python practice/day-13/02-reading-coverage/assert_bug.py
python practice/day-13/02-reading-coverage/branch_bug.py
python practice/day-13/02-reading-coverage/exercise_1_both_branches.py
python -m pytest -q --cov=app --cov-report=html
python -m http.server 8000 --directory htmlcov
```

## Workbase: what this lecture adds

### `grading.py`: a small module to measure

```python
# path: fastapi-in-14-days/practice/day-13/02-reading-coverage/grading.py
PASS_MARK = 50

def grade(score: int) -> str:
    """Pass at the pass mark or above."""

    if score >= PASS_MARK:
        return "pass"
    return "fail"
```

### `test_grading.py`: a test that measures the grading module

```python
# path: fastapi-in-14-days/practice/day-13/02-reading-coverage/test_grading.py
from grading import grade

def test_pass():
    assert grade(80) == "pass"
```

## Validate

```bash
python -m pytest -q --cov=app --cov-report=term-missing
```

Expected:

```text
........................................................................ [ 92%]
......                                                                   [100%]
================================ tests coverage ================================
_______________ coverage: platform linux, python 3.14.6-final-0 ________________

Name                         Stmts   Miss  Cover   Missing
----------------------------------------------------------
app/__init__.py                  0      0   100%
app/activity.py                 24      3    88%   12, 34-35
app/core/__init__.py             0      0   100%
app/core/config.py              18      1    94%   29
app/core/cors.py                 6      0   100%
app/core/database.py            21      4    81%   67-72
app/core/errors.py              30      0   100%
app/core/logging_config.py      15      0   100%
app/core/security.py            22      2    91%   50-55
app/dependencies.py             52      1    98%   34
app/main.py                     23      0   100%
app/models/__init__.py           7      0   100%
app/models/activity_log.py      12      0   100%
app/models/comment.py           13      0   100%
app/models/membership.py        12      0   100%
app/models/project.py           15      0   100%
app/models/task.py              17      0   100%
app/models/user.py              12      0   100%
app/models/workspace.py         12      0   100%
app/pagination.py               17      0   100%
app/routers/__init__.py          0      0   100%
app/routers/activity.py         11      0   100%
app/routers/auth.py             29      0   100%
app/routers/comments.py         16      0   100%
app/routers/projects.py         34      0   100%
app/routers/tasks.py            50      1    98%   115
app/routers/users.py            15      0   100%
app/routers/workspaces.py       52      1    98%   190
app/schemas/__init__.py          0      0   100%
app/schemas/activity.py          5      0   100%
app/schemas/auth.py              3      0   100%
app/schemas/comment.py           6      0   100%
app/schemas/project.py          19      0   100%
app/schemas/task.py             30      0   100%
app/schemas/user.py             12      0   100%
app/schemas/workspace.py        16      0   100%
app/task_filters.py             33      0   100%
----------------------------------------------------------
TOTAL                          659     13    98%
78 passed in 2.92s
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Covered is not tested: a test needs an assert | `exit code 0` | `grade(30)` | `# path: fastapi-in-14-days/practice/day-13/02-reading-coverage/assert_bug.py`<br>`assert grade(30) == "fail"` |
| An untested branch hides its bugs: test every branch | `exit code 0` |  | `# path: fastapi-in-14-days/practice/day-13/02-reading-coverage/branch_bug.py`<br>`def test_fail():`<br>`assert grade(20) == "fail"` |

## Exercise

**Even or odd** (`exercise_1_both_branches.py`)

- Given: a function parity(n) that returns even or odd
- Task: write it, and one test per branch; run them
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-13/02-reading-coverage/exercise_1_both_branches.py
import pytest

def parity(n: int) -> str:
    """Even or odd."""
    return "even" if n % 2 == 0 else "odd"

def test_even():
    assert parity(4) == "even"

def test_odd():
    assert parity(7) == "odd"

if __name__ == "__main__":
    flags = ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **What doesn't a hundred percent line coverage tell you?**
   Whether the tests check the right answers.
2. **Why is the Missing column more useful than the percentage?**
   It names the exact lines nobody tested.
3. **Why is an untested security branch worse than an untested log line?**
   If it's wrong, an attacker gets in. A wrong log line only misleads you.

## Try it

Start the same server, click app slash routers slash tasks dot py, and find the one red line.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
