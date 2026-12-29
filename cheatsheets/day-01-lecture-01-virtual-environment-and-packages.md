# Day 1, Lecture 1: The virtual environment and the packages

*FastAPI in 14 Days · Day 1 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> A virtual environment is one project's own Python and packages; `requirements.txt` pins their exact versions.

## Key ideas

- `which python` must end in `.venv/bin/python` once the environment is active.
- Inside a virtual environment, `sys.prefix != sys.base_prefix`.
- `importlib.metadata.version("fastapi")` reads an installed package's version.
- A pin is `name==version`: split it on `"=="`, not `"="`.
- Compare versions as numbers, not as text: `"0.166.0" > "0.99.0"` is `False`.
- FastAPI is built on Starlette (the web part) and pydantic (data checks): pip installed them as dependencies.

## Commands

```bash
mkdir -p practice/day-01/01-virtual-environment-and-packages
which python
cat requirements.txt
python practice/day-01/01-virtual-environment-and-packages/example_d01_l01_01.py
python practice/day-01/01-virtual-environment-and-packages/example_d01_l01_02.py
python practice/day-01/01-virtual-environment-and-packages/example_d01_l01_03.py
python practice/day-01/01-virtual-environment-and-packages/split_bug.py
python practice/day-01/01-virtual-environment-and-packages/compare_bug.py
python practice/day-01/01-virtual-environment-and-packages/exercise_1_pins.py
python -c 'import fastapi; print(fastapi.__version__)'
pip list | grep -i -E 'pydantic|starlette'
```

## Examples

### `example_d01_l01_01.py`: are we inside the virtual environment?

```python
# path: fastapi-in-14-days/practice/day-01/01-virtual-environment-and-packages/example_d01_l01_01.py
import sys
from pathlib import Path

# sys.prefix: this Python's folder; base_prefix: where it came from.
print(sys.prefix != sys.base_prefix)

# Path(p).name is the last part of the path.
print(Path(sys.prefix).name)
```

Output:

```text
True
.venv
```

True, and .venv. This Python lives in the project's own folder, so the packages it sees are the project's packages, and nothing installed for another project can get in the way.

### `example_d01_l01_02.py`: the installed versions, read by Python

```python
# path: fastapi-in-14-days/practice/day-01/01-virtual-environment-and-packages/example_d01_l01_02.py
# version(name) reads an installed package's version.
from importlib.metadata import version

for name in ["fastapi", "uvicorn",
             "pydantic-settings"]:
    print(name, version(name))
```

Output:

```text
fastapi 0.166.0
uvicorn 0.56.0
pydantic-settings 2.16.4
```

Exactly the pinned versions: zero point one six six point zero, zero point five six point zero, and two point sixteen point four. Pinning means everyone on this course runs the same code, so the same command gives the same output on your computer and on mine.

### `example_d01_l01_03.py`: FastAPI is built on Starlette and pydantic

```python
# path: fastapi-in-14-days/practice/day-01/01-virtual-environment-and-packages/example_d01_l01_03.py
from importlib.metadata import version
from fastapi import FastAPI
from starlette.applications import Starlette

# issubclass(A, B) asks whether A is built on B.
print(issubclass(FastAPI, Starlette))
print("starlette", version("starlette"))
print("pydantic", version("pydantic"))
```

Output:

```text
True
starlette 1.11.2
pydantic 2.14.4
```

True: a FastAPI app is a Starlette app with more on top. We never listed Starlette or pydantic in requirements.txt. pip installed them because FastAPI needs them. They're called dependencies.

## Validate

```bash
python -c 'import fastapi; print(fastapi.__version__)'
```

Expected:

```text
0.166.0
```

```bash
which python
```

Expected:

```text
/home/you/fastapi-in-14-days/.venv/bin/python
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A pin uses two equals signs, so splitting on one gives three pieces | `ValueError: too many values to unpack (expected 2, got 3)` | `name, pinned = line.split("=")` | `# path: fastapi-in-14-days/practice/day-01/01-virtual-environment-and-packages/split_bug.py`<br>`name, pinned = line.split("==")` |
| Strings compare letter by letter, so 0.166.0 looks older than 0.99.0 | `False` | `print(have > need)` | `# path: fastapi-in-14-days/practice/day-01/01-virtual-environment-and-packages/compare_bug.py`<br>`print(as_numbers(have) > as_numbers(need))` |

## Exercise

**Count the pins** (`exercise_1_pins.py`)

- Given: requirements.txt in the project folder
- Task: print how many packages it pins, then the pinned uvicorn version
- Expected: `12 / 0.56.0` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-01/01-virtual-environment-and-packages/exercise_1_pins.py
from pathlib import Path

# Path(p).read_text() reads the whole file as text.
text = Path("requirements.txt").read_text()
lines = text.split()
pins = dict(line.split("==") for line in lines)
print(len(pins))
print(pins["uvicorn[standard]"])
```

</details>

## Recap

1. **Why do we use a virtual environment instead of installing packages for the whole computer?**
   So each project has its own packages at its own versions, and one project can't break another.
2. **Why does requirements.txt pin exact versions?**
   So everyone installs exactly the same code, and the same command gives the same result for everyone.

## Try it

List the installed packages and find the ones FastAPI brought with it. grep keeps only the lines that mention pydantic or starlette.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
