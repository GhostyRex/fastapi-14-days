# Day 13, Lecture 4: Running the tests you need

*FastAPI in 14 Days · Day 13 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Run only the tests you need: one file, one test, the names that match, or stop at the first failure.

## Key ideas

- `python -m pytest tests/test_tokens.py` runs one file.
- `-k "expired or settings"` runs the tests whose names match part of the text.
- `-x` stops at the first failure.
- A test's id is the file, two colons, and its name: `tests/test_tokens.py::test_expired_token_is_rejected`.
- `--cov-fail-under=90` fails the run when coverage drops below 90 percent.

## Commands

```bash
mkdir -p practice/day-13/04-running-the-tests-you-need
python practice/day-13/04-running-the-tests-you-need/example_d13_l04_01.py
python practice/day-13/04-running-the-tests-you-need/example_d13_l04_02.py
python practice/day-13/04-running-the-tests-you-need/k_bug.py
python practice/day-13/04-running-the-tests-you-need/node_bug.py
python practice/day-13/04-running-the-tests-you-need/exercise_1_pick.py
python -m pytest tests/test_tokens.py -q
python -m pytest -q -k expired
python -m pytest -q --cov=app --cov-fail-under=100 > /dev/null; echo exit code: $?
```

## Examples

### `example_d13_l04_01.py`: -k: run the tests whose names match

```python
# path: fastapi-in-14-days/practice/day-13/04-running-the-tests-you-need/example_d13_l04_01.py
import pytest

def test_expired_token():
    assert True

def test_malformed_token():
    assert True

def test_settings():
    assert True

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    # -k "a or b": tests whose names match a or b.
    flags += ["-k", "expired or settings"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
..                                                                       [100%]
2 passed, 1 deselected in 0.01s
exit code 0
```

Two passed, one deselected. dash k takes words joined with and, or, and not.

### `example_d13_l04_02.py`: -x: stop at the first failure

```python
# path: fastapi-in-14-days/practice/day-13/04-running-the-tests-you-need/example_d13_l04_02.py
import pytest

def test_first():
    assert True

def test_second():
    assert 1 == 2

def test_third():
    assert True

if __name__ == "__main__":
    flags = ["-q", "-p", "no:cacheprovider"]
    # -x stops at the first failure.
    flags += ["-W", "ignore", "-x"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

Output:

```text
.F
=================================== FAILURES ===================================
_________________________________ test_second __________________________________
    def test_second():
>       assert 1 == 2
E       assert 1 == 2
practice/day-13/04-running-the-tests-you-need/example_d13_l04_02.py:8: AssertionError
=========================== short test summary info ============================
FAILED practice/day-13/04-running-the-tests-you-need/example_d13_l04_02.py::test_second
!!!!!!!!!!!!!!!!!!!!!!!!!! stopping after 1 failures !!!!!!!!!!!!!!!!!!!!!!!!!!!
1 failed, 1 passed in 0.02s
exit code 1
```

One failed, one passed, and test third never ran. Fix one thing at a time.

## Validate

```bash
python -m pytest tests/test_tokens.py -q
```

Expected:

```text
.....                                                                    [100%]
5 passed in 0.10s
```

```bash
python -m pytest -q -k expired
```

Expected:

```text
.                                                                        [100%]
1 passed, 93 deselected in 0.14s
```

```bash
python -m pytest -q --cov=app --cov-fail-under=100 > /dev/null; echo exit code: $?
```

Expected:

```text
exit code: 0
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| -k matches part of the test's name | `exit code 5` | `flags += ["-k", "expiry"]` | `# path: fastapi-in-14-days/practice/day-13/04-running-the-tests-you-need/k_bug.py`<br>`flags += ["-k", "expired"]` |
| A test's id is the file, two colons, and its name | `ERROR: file or directory not found: practice/day-13/04-running-the-tests-you-need/node_bug` | `test = __file__ + ":test_expired_token"` | `# path: fastapi-in-14-days/practice/day-13/04-running-the-tests-you-need/node_bug.py`<br>`test = __file__ + "::test_expired_token"` |

## Exercise

**Short and long** (`exercise_1_pick.py`)

- Given: three tests: test_short_title, test_long_title, test_other
- Task: run only the title tests with dash k, quietly, and print the exit code
- Expected: `exit code 0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-13/04-running-the-tests-you-need/exercise_1_pick.py
import pytest

def test_short_title():
    assert True

def test_long_title():
    assert True

def test_other():
    assert False

if __name__ == "__main__":
    flags = ["-k", "title"]
    flags += ["-p", "no:cacheprovider"]
    flags += ["-p", "no:terminal"]
    code = pytest.main([__file__, *flags])
    print("exit code", code)
```

</details>

## Recap

1. **Which flag reruns only what just broke?**
   dash dash l f, last failed.
2. **When would you run the whole suite?**
   Before every commit.

## Try it

Break a test on purpose, run with dash x, fix it, and run with dash dash l f.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
