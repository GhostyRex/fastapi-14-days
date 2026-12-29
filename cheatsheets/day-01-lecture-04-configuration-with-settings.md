# Day 1, Lecture 4: Configuration with settings

*FastAPI in 14 Days · Day 1 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Settings come from the code's defaults, a `.env` file and environment variables; the app no longer hard-codes its name.

## Key ideas

- A `BaseSettings` field `app_name` reads the variable `APP_NAME` (case doesn't matter, underscores do).
- Priority: a real environment variable, then `.env`, then the default in the code.
- Values are converted and checked: `PAGE_SIZE=fifty` for an `int` stops the app at start-up with a clear error.
- `true`, `false`, `yes`, `no`, `1` and `0` become real booleans.
- `.env.example` goes with the project, with safe values; `.env` holds your real values and stays on your computer.
- `APP_NAME='Test API' uvicorn ...` sets a variable for one command only.

## Commands

```bash
mkdir -p practice/day-01/04-configuration-with-settings
python practice/day-01/04-configuration-with-settings/example_d01_l04_01.py
python practice/day-01/04-configuration-with-settings/example_d01_l04_02.py
python practice/day-01/04-configuration-with-settings/example_d01_l04_03.py
cp .env.example .env
python practice/day-01/04-configuration-with-settings/name_bug.py
python practice/day-01/04-configuration-with-settings/type_bug.py
python practice/day-01/04-configuration-with-settings/exercise_1_debug.py
APP_NAME='Test API' uvicorn app.main:app --port 8001
curl -s http://127.0.0.1:8001/openapi.json | head -c 66
uvicorn app.main:app --port 8001
curl -s http://127.0.0.1:8001/openapi.json | head -c 70
```

## Examples

### `example_d01_l04_01.py`: an environment variable overrides the default

```python
# path: fastapi-in-14-days/practice/day-01/04-configuration-with-settings/example_d01_l04_01.py
import os
from pydantic_settings import BaseSettings

# BaseSettings fills fields from environment variables:
class Settings(BaseSettings):
    """The demo's settings."""
    app_name: str = "Demo"

print(Settings().app_name)

# os.environ holds the environment variables.
os.environ["APP_NAME"] = "From the environment"
print(Settings().app_name)
```

Output:

```text
Demo
From the environment
```

Demo, the default, then From the environment. The field app name is filled from the variable app name in capitals. Upper or lower case doesn't matter.

### `example_d01_l04_02.py`: settings convert text to the declared type

```python
# path: fastapi-in-14-days/practice/day-01/04-configuration-with-settings/example_d01_l04_02.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """The demo's settings."""
    port: int = 8000

os.environ["PORT"] = "9000"
settings = Settings()
kind = type(settings.port).__name__
print(settings.port, kind)
```

Output:

```text
9000 int
```

Nine thousand, as an int. The text was converted and checked. If it couldn't be converted, Settings would refuse to start. We'll see that in a bug fix.

### `example_d01_l04_03.py`: the environment beats the env file, and the env file beats the default

```python
# path: fastapi-in-14-days/practice/day-01/04-configuration-with-settings/example_d01_l04_03.py
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

# __file__ is the path of the running script.
HERE = Path(__file__).parent
env = HERE / "demo.env"
text = "APP_NAME=From the file\nAPP_VERSION=2.0\n"

# Path(p).write_text(s) saves s as the file p.
env.write_text(text)

# SettingsConfigDict(env_file=p) also reads file p.
config = SettingsConfigDict(env_file=env)

class Settings(BaseSettings):
    """The demo's settings."""
    app_name: str = "Demo"
    app_version: str = "0.1.0"
    model_config = config

print(Settings().app_name, Settings().app_version)
os.environ["APP_NAME"] = "From the environment"
print(Settings().app_name, Settings().app_version)
```

Output:

```text
From the file 2.0
From the environment 2.0
```

First, both values from the file. Then the name from the environment, and the version still from the file. The order is: a real environment variable wins, then the env file, then the default in the code.

## Workbase: what this lecture adds

### `app/core/config.py`: the settings: name and version, from the environment or .env

```python
# path: fastapi-in-14-days/app/core/config.py
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict

class Settings(BaseSettings):
    """The app's settings, read at start-up."""
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8"
    )

settings = Settings()
```

### `.env.example`: every setting, with a safe example value: shared

```text
# path: fastapi-in-14-days/.env.example
APP_NAME=Workbase API
APP_VERSION=0.1.0
```

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import FastAPI
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)


@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The variable's name must match the field, underscore included | `Demo` | `os.environ["APPNAME"] = "Workbase API"` | `# path: fastapi-in-14-days/practice/day-01/04-configuration-with-settings/name_bug.py`<br>`os.environ["APP_NAME"] = "Workbase API"` |
| A setting that can't be converted stops the program at start-up | `    For further information visit https://errors.pydantic.dev/2.14/v/int_parsing` | `os.environ["PAGE_SIZE"] = "fifty"` | `# path: fastapi-in-14-days/practice/day-01/04-configuration-with-settings/type_bug.py`<br>`os.environ["PAGE_SIZE"] = "50"` |

## Exercise

**Read a boolean** (`exercise_1_debug.py`)

- Given: a setting debug: bool = False
- Task: set DEBUG to true and print it, then set it to 0 and print it
- Expected: `True / False` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-01/04-configuration-with-settings/exercise_1_debug.py
import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """The exercise's settings."""
    debug: bool = False

os.environ["DEBUG"] = "true"
print(Settings().debug)
os.environ["DEBUG"] = "0"
print(Settings().debug)
```

</details>

## Recap

1. **Which wins when a value is in both .env and the shell environment?**
   The shell environment. Then the .env file, then the default in the code.
2. **Why does .env.example go with the project, but .env does not?**
   The example shows everyone which settings exist, with safe values. .env holds your real values, which can be secrets, so it stays on your computer.

## Try it

Change app version in .env to zero point two point zero, restart the server, and find the new version at the top of /docs. Then put it back to zero point one point zero.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
