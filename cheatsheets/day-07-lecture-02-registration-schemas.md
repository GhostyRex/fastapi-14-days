# Day 7, Lecture 2: Registration schemas

*FastAPI in 14 Days · Day 7 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Describe registration with `UserCreate` and `UserRead`, and store emails in lower case.

## Key ideas

- `email: EmailStr` checks the address and lowercases only the domain.
- `@field_validator("email")` with `@classmethod` runs on that field; it must return the value.
- `UserRead` has no password field, so it can't leak one.
- `field_validator` names the field exactly as it is spelled in the class.
- `Field(min_length=..., max_length=...)` limits the name and the password.

## Commands

```bash
mkdir -p practice/day-07/02-registration-schemas
python practice/day-07/02-registration-schemas/example_d07_l02_01.py
python practice/day-07/02-registration-schemas/example_d07_l02_02.py
python practice/day-07/02-registration-schemas/field_name_bug.py
python practice/day-07/02-registration-schemas/return_bug.py
python practice/day-07/02-registration-schemas/exercise_1_username.py
PYTHONPATH=. python practice/day-07/02-registration-schemas/check_email.py
```

## Examples

### `example_d07_l02_01.py`: EmailStr validates, and lowercases only the domain

```python
# path: fastapi-in-14-days/practice/day-07/02-registration-schemas/example_d07_l02_01.py
from pydantic import BaseModel, EmailStr
from pydantic import ValidationError

class Signup(BaseModel):
    """What a client sends to sign up."""
    # EmailStr accepts only a well-formed email.
    email: EmailStr

print(Signup(email="Ana@Example.com").email)

try:
    Signup(email="nope")
except ValidationError as error:
    print(error.errors()[0]["type"])
```

Output:

```text
Ana@example.com
value_error
```

Ana, still with a capital A, at example dot com, then a value error. EmailStr lowercases the domain but keeps the part before the at sign as typed. So without our help, Ana with a capital and ana without would be two different accounts.

### `example_d07_l02_02.py`: a read schema with no password field cannot leak one

```python
# path: fastapi-in-14-days/practice/day-07/02-registration-schemas/example_d07_l02_02.py
from pydantic import BaseModel, ConfigDict

class UserRead(BaseModel):
    """What a client sees of a user."""
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    email: str

class User:
    """A user, as the database keeps it."""

    def __init__(self) -> None:
        """Give the user an id, email and hash."""
        self.id = 1
        self.email = "ana@example.com"
        self.hashed_password = "secret"

read = UserRead.model_validate(User())
print(read.model_dump())
```

Output:

```text
{'id': 1, 'email': 'ana@example.com'}
```

The id and the email, and nothing else. UserRead has no password field of any kind, so the hash has nowhere to go. With response model, every response is filtered this way.

## Workbase: what this lecture adds

### `check_email.py`: checks Workbase's email lowercasing

```python
# path: fastapi-in-14-days/practice/day-07/02-registration-schemas/check_email.py
from app.schemas.user import UserCreate

user = UserCreate(
    email="Ana@Example.com",
    full_name="Ana",
    password="x",
)
print(user.email)
```

### `app/schemas/user.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/schemas/user.py
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

class UserCreate(BaseModel):
    """What a client sends to register."""
    email: EmailStr
    full_name: str = Field(
        min_length=1, max_length=100
    )
    password: str = Field(
        min_length=1, max_length=128
    )
    # field_validator(name) runs on that field's value:
    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        """Store the email in lower case."""
        return value.lower()

class UserRead(BaseModel):
    """What a client sees of a user."""
    model_config = ConfigDict(
        from_attributes=True
    )
    id: int
    email: str
    full_name: str
```

## Validate

```bash
PYTHONPATH=. python practice/day-07/02-registration-schemas/check_email.py
```

Expected:

```text
ana@example.com
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Field_validator names a field exactly | `For further information visit https://errors.pydantic.dev/2.14/u/decorator-missing-field` | `@field_validator("Email")` | `# path: fastapi-in-14-days/practice/day-07/02-registration-schemas/field_name_bug.py`<br>`@field_validator("email")` |
| A validator must return the value | `None` | `value.lower()` | `# path: fastapi-in-14-days/practice/day-07/02-registration-schemas/return_bug.py`<br>`return value.lower()` |

## Exercise

**Tidy usernames** (`exercise_1_username.py`)

- Given: a model with a username field
- Task: add a field_validator that strips spaces and lowercases the username, then print it for two spaces, Ana, and a space
- Expected: `ana` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-07/02-registration-schemas/exercise_1_username.py
from pydantic import BaseModel, field_validator

class Signup(BaseModel):
    """What a client sends to sign up."""
    username: str

    @field_validator("username")
    @classmethod
    def tidy(cls, value: str) -> str:
        """Strip the spaces, and lowercase it."""
        return value.strip().lower()

print(Signup(username="  Ana ").username)
```

</details>

## Recap

1. **Why two separate schemas for users?**
   What a client sends has a password. What we send back must never have one.
2. **What does lowercasing the email protect us from?**
   Two accounts for the same person, Ana with a capital and ana without.

## Try it

In check email, change the email to nope, run it, and read the error.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
