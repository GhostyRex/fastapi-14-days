# Day 1, Lecture 3: Running the server and the automatic docs

*FastAPI in 14 Days · Day 1 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Uvicorn runs the app as a server; `/docs` and `/redoc` draw the OpenAPI schema FastAPI builds from your code.

## Key ideas

- `uvicorn app.main:app --reload`: import the module `app.main`, use its variable `app`, restart on every save.
- The server runs in its own terminal until you press **Ctrl+C** there.
- `127.0.0.1:8000` means this computer, port 8000.
- `curl -s URL` sends a request; `-o /dev/null -w '%{http_code}\n'` prints only the status code.
- The bare address `/` answers `{"detail":"Not Found"}`: correct, only `/health` exists.
- An import string needs a colon: `module:name`, never `module.name`.
- Use `--reload` while developing, never in production.

## Commands

```bash
mkdir -p practice/day-01/03-running-the-server-and-the-docs
python practice/day-01/03-running-the-server-and-the-docs/example_d01_l03_01.py
python practice/day-01/03-running-the-server-and-the-docs/example_d01_l03_02.py
uvicorn app.main:app --reload
curl -s http://127.0.0.1:8000/health
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/docs
curl -s http://127.0.0.1:8000/
python practice/day-01/03-running-the-server-and-the-docs/url_bug.py
python practice/day-01/03-running-the-server-and-the-docs/import_string_bug.py
python practice/day-01/03-running-the-server-and-the-docs/exercise_1_status.py
```

## Examples

### `example_d01_l03_01.py`: an import string: module, colon, name

```python
# path: fastapi-in-14-days/practice/day-01/03-running-the-server-and-the-docs/example_d01_l03_01.py
# import_from_string("mod:name") finds name in mod.
from uvicorn.importer import import_from_string

dumps = import_from_string("json:dumps")

# f.__name__ is the function's own name.
print(dumps.__name__)
print(dumps({"status": "ok"}))
```

Output:

```text
dumps
{"status": "ok"}
```

dumps, then status ok written as JSON text, with double quotes. So app.main:app means: import the module app dot main, and use the variable called app inside it.

### `example_d01_l03_02.py`: the OpenAPI schema is generated from the code

```python
# path: fastapi-in-14-days/practice/day-01/03-running-the-server-and-the-docs/example_d01_l03_02.py
from fastapi import FastAPI

app = FastAPI(title="Demo", version="1.0")

@app.get("/ping")
def ping() -> dict[str, bool]:
    """Answer with pong."""
    return {"pong": True}

# app.openapi() builds the schema, as a dictionary.
schema = app.openapi()
print(schema["info"])
print(list(schema["paths"]))  # ['/ping']
print(list(schema["paths"]["/ping"]))  # ['get']
```

Output:

```text
{'title': 'Demo', 'version': '1.0'}
['/ping']
['get']
```

The title and version we gave the app, the one path, and the one method, get. Nobody wrote this description by hand: FastAPI read it from the code. The docs page draws it.

## Workbase: what this lecture adds

### `app/main.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/main.py
from fastapi import FastAPI

app = FastAPI(title="Workbase API")

@app.get("/health")
def health() -> dict[str, str]:
    """Say that the service is up."""
    return {"status": "ok"}
```

## Validate

```bash
curl -s http://127.0.0.1:8000/health
```

Expected:

```text
{"status":"ok"}
```

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/docs
```

Expected:

```text
200
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A typo in the path gives 404, not the app's answer | `urllib.error.HTTPError: HTTP Error 404: Not Found` | `url = "http://127.0.0.1:8000/healthz"` | `# path: fastapi-in-14-days/practice/day-01/03-running-the-server-and-the-docs/url_bug.py`<br>`url = "http://127.0.0.1:8000/health"` |
| Uvicorn's import string needs a colon between module and name | `uvicorn.importer.ImportFromStringError: Import string "json.dumps" must be in format "<mod` | `found = import_from_string("json.dumps")` | `# path: fastapi-in-14-days/practice/day-01/03-running-the-server-and-the-docs/import_string_bug.py`<br>`found = import_from_string("json:dumps")` |

## Exercise

**Status code and body** (`exercise_1_status.py`)

- Given: the server running on port 8000
- Task: print the status code of GET /health, then the value of status
- Expected: `200 / ok` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-01/03-running-the-server-and-the-docs/exercise_1_status.py
import json
from urllib.request import urlopen

url = "http://127.0.0.1:8000/health"

with urlopen(url) as response:
    print(response.status)
    print(json.load(response)["status"])
```

</details>

## Recap

1. **What does app.main:app mean in the uvicorn command?**
   Import the module app dot main, and use the variable called app inside it.
2. **What does --reload do, and when would you not use it?**
   It restarts the server whenever a file changes. You use it while developing, never in production, where the code doesn't change and the watching costs time.

## Try it

Start the server with --reload, change the health check, save, and watch the server terminal restart. Then change it back to ok.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
