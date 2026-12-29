# Day 8, Lecture 1: How tokens work, and a secret key

*FastAPI in 14 Days · Day 8 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> A JWT carries the user's id, signed with a secret key; Workbase refuses to start without a real key.

## Key ideas

- A JWT is three base64 parts: header, payload, signature. It is signed, not encrypted: anyone can read it.
- The signature proves nobody changed the token; only the server's key can make it.
- `SECRET_KEY` is a setting; a validator refuses the placeholder and keys shorter than 32 characters.
- Make a real key with `python -c 'import secrets; print(secrets.token_urlsafe(32))'`.
- Match the placeholder's start (`change-me`), not one exact value.

## Commands

```bash
mkdir -p practice/day-08/01-how-tokens-work
pip show pyjwt | grep Version
pip show python-multipart | grep Version
python practice/day-08/01-how-tokens-work/example_d08_l01_01.py
python practice/day-08/01-how-tokens-work/example_d08_l01_02.py
python practice/day-08/01-how-tokens-work/example_d08_l01_03.py
grep -v ^SECRET_KEY= .env.example > .env
echo SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))') >> .env
python practice/day-08/01-how-tokens-work/padding_bug.py
python practice/day-08/01-how-tokens-work/placeholder_bug.py
python practice/day-08/01-how-tokens-work/exercise_1_key.py
PYTHONPATH=. python practice/day-08/01-how-tokens-work/check_settings.py
SECRET_KEY=change-me-then-generate-a-real-key PYTHONPATH=. python practice/day-08/01-how-tokens-work/check_settings.py
```

## Examples

### `example_d08_l01_01.py`: a JWT is signed, not encrypted: anyone can read the payload

```python
# path: fastapi-in-14-days/practice/day-08/01-how-tokens-work/example_d08_l01_01.py
import base64
import jwt

key = "a-secret-key-for-this-example-only-32b"

# jwt.encode(claims, key, algorithm) signs a token.
token = jwt.encode({"sub": "7"}, key, "HS256")
print(token.count("."))
payload = token.split(".")[1]

# urlsafe_b64decode(s) turns base64 text into bytes.
data = base64.urlsafe_b64decode(payload + "==")

# b.decode() turns bytes into text.
print(data.decode())
```

Output:

```text
2
{"sub":"7"}
```

Two dots, three parts. And the payload, sub seven, read without the key. Never put a secret in a token: a password, an address, anything private.

### `example_d08_l01_02.py`: the signature proves nobody changed the token

```python
# path: fastapi-in-14-days/practice/day-08/01-how-tokens-work/example_d08_l01_02.py
import jwt

key = "a-secret-key-for-this-example-only-32b"
ALLOWED = ["HS256"]
token = jwt.encode({"sub": "7"}, key, "HS256")

# jwt.decode(token, key, algorithms) checks, then reads.
print(jwt.decode(token, key, algorithms=ALLOWED))
header, payload, signature = token.split(".")
other = jwt.encode({"sub": "1"}, key, "HS256")
forged = other.split(".")[1]
fake = f"{header}.{forged}.{signature}"

try:
    jwt.decode(fake, key, algorithms=ALLOWED)

# InvalidSignatureError: the token was changed:
except jwt.InvalidSignatureError as error:
    print(error)
```

Output:

```text
{'sub': '7'}
Signature verification failed
```

The payload, then: signature verification failed. The signature is computed from the header, the payload, and the key. Change one letter of the payload, and the signature no longer fits. Only someone with the key can make a new one.

### `example_d08_l01_03.py`: settings that refuse to load without a good key

```python
# path: fastapi-in-14-days/practice/day-08/01-how-tokens-work/example_d08_l01_03.py
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """The settings, with a required key."""
    secret_key: str = Field(min_length=32)

for values in [{"secret_key": "short"}, {}]:
    try:
        Settings(**values)
    except ValidationError as error:
        print(error.errors()[0]["type"])
```

Output:

```text
string_too_short
missing
```

string too short, then missing. A forgotten key stops the app at startup, instead of quietly shipping an insecure one.

## Workbase: what this lecture adds

### `check_settings.py`: loads the settings

```python
# path: fastapi-in-14-days/practice/day-08/01-how-tokens-work/check_settings.py
from app.core.config import settings

long_enough = len(settings.secret_key) >= 32
minutes = settings.access_token_expire_minutes
print(long_enough, minutes)
```

### `app/core/config.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/config.py
from pydantic import Field, field_validator
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

class Settings(BaseSettings):
    """The app's settings, read at start-up."""
    app_name: str = "Workbase API"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./workbase.db"
    secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 30
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8"
    )

    @field_validator("secret_key")
    @classmethod
    def reject_placeholder(
        cls, value: str
    ) -> str:
        """Refuse the placeholder key."""

        if value.startswith("change-me"):
            raise ValueError(
                "Set a real SECRET_KEY in .env"
                " (see the Day 8 lesson)"
            )
        return value

settings = Settings()
```

### `.env.example`: as it stands at the end of this lecture

```text
# path: fastapi-in-14-days/.env.example
APP_NAME=Workbase API
APP_VERSION=0.1.0
DATABASE_URL=sqlite:///./workbase.db
SECRET_KEY=change-me-then-generate-a-real-key-with-the-command-in-the-lesson
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

## Validate

```bash
PYTHONPATH=. python practice/day-08/01-how-tokens-work/check_settings.py
```

Expected:

```text
True 30
```

```bash
SECRET_KEY=change-me-then-generate-a-real-key PYTHONPATH=. python practice/day-08/01-how-tokens-work/check_settings.py
```

Expected:

```text
Traceback (most recent call last):
  File "practice/day-08/01-how-tokens-work/check_settings.py", line 2, in <module>
    from app.core.config import settings
  File "app/core/config.py", line 33, in <module>
    settings = Settings()
  File "/home/you/fastapi-in-14-days/.venv/lib/python3.x/site-packages/pydantic_settings/main.py", line 292, in __init__
    super().__init__(**__pydantic_self__.__class__._settings_build_values(sources, init_kwargs))
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/you/fastapi-in-14-days/.venv/lib/python3.x/site-packages/pydantic/main.py", line 280, in __init__
    validated_self = self.__pydantic_validator__.validate_python(data, self_instance=self)
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
secret_key
  Value error, Set a real SECRET_KEY in .env (see the Day 8 lesson) [type=value_error, input_value='change-me-then-generate-a-real-key', input_type=str]
    For further information visit https://errors.pydantic.dev/2.14/v/value_error
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A JWT's parts are base64 without padding | `binascii.Error: Incorrect padding` | `data = base64.urlsafe_b64decode(payload)` | `# path: fastapi-in-14-days/practice/day-08/01-how-tokens-work/padding_bug.py`<br>`data = base64.urlsafe_b64decode(payload + "==")` |
| Match the placeholder's start, not one exact value | `False` | `if value == "change-me":` | `# path: fastapi-in-14-days/practice/day-08/01-how-tokens-work/placeholder_bug.py`<br>`if value.startswith("change-me"):` |

## Exercise

**Random keys** (`exercise_1_key.py`)

- Given: the secrets module
- Task: make two keys with token_urlsafe(32), print the length of the first, and whether the two differ
- Expected: `43 / True` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-08/01-how-tokens-work/exercise_1_key.py
import secrets

# secrets.token_urlsafe(n): n random bytes, as text.
first = secrets.token_urlsafe(32)
second = secrets.token_urlsafe(32)
print(len(first))
print(first != second)
```

</details>

## Recap

1. **If a JWT isn't encrypted, what stops a user editing their own token?**
   The signature. It no longer fits, and only the key can make a new one.
2. **Why must .env never be shared, while .env.example is?**
   .env holds the real key. The example only shows which settings exist, with a placeholder.
3. **Why do we want the app to fail at startup when the key is missing?**
   So it can't run quietly with an insecure key. The error says exactly what to fix.

## Try it

Run grep SECRET_KEY .env, and check that your key looks random.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
