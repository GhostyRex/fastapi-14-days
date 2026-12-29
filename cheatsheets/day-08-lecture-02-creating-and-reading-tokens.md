# Day 8, Lecture 2: Creating and reading tokens

*FastAPI in 14 Days · Day 8 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Create a token with an expiry, and read it back safely, getting `None` for any bad token.

## Key ideas

- `jwt.encode({"sub": str(user_id), "exp": expires}, key, algorithm="HS256")` makes a token.
- `sub` must be a string; `exp` is checked by `decode`, which refuses an expired token.
- Always pass `algorithms=["HS256"]` when decoding.
- Every token error is an `InvalidTokenError`: catch the parent, return `None`.
- `create_access_token` and `decode_access_token` live in `app/core/security.py`.

## Commands

```bash
mkdir -p practice/day-08/02-creating-and-reading-tokens
python practice/day-08/02-creating-and-reading-tokens/example_d08_l02_01.py
python practice/day-08/02-creating-and-reading-tokens/example_d08_l02_02.py
python practice/day-08/02-creating-and-reading-tokens/algorithms_bug.py
python practice/day-08/02-creating-and-reading-tokens/except_bug.py
python practice/day-08/02-creating-and-reading-tokens/exercise_1_round_trip.py
PYTHONPATH=. python practice/day-08/02-creating-and-reading-tokens/check_token.py
```

## Examples

### `example_d08_l02_01.py`: decode checks exp, and refuses an expired token

```python
# path: fastapi-in-14-days/practice/day-08/02-creating-and-reading-tokens/example_d08_l02_01.py
from datetime import datetime, timedelta, timezone
import jwt

key = "a-secret-key-for-this-example-only-32b"

# now(timezone.utc): the time in UTC; timedelta: a gap.
now = datetime.now(timezone.utc)
past = now - timedelta(minutes=1)
claims = {"sub": "7", "exp": past}
token = jwt.encode(claims, key, "HS256")

try:
    jwt.decode(token, key, algorithms=["HS256"])

# ExpiredSignatureError: the token's exp has passed:
except jwt.ExpiredSignatureError as error:
    print(error)
```

Output:

```text
Signature has expired
```

Signature has expired. decode checks the time for us. A stolen token is only useful until then, which is why Workbase's tokens last thirty minutes.

### `example_d08_l02_02.py`: sub must be a string, and every token error is an InvalidTokenError

```python
# path: fastapi-in-14-days/practice/day-08/02-creating-and-reading-tokens/example_d08_l02_02.py
import jwt

key = "a-secret-key-for-this-example-only-32b"
token = jwt.encode({"sub": 7}, key, "HS256")

try:
    jwt.decode(token, key, algorithms=["HS256"])

# InvalidTokenError: the parent of every token error:
except jwt.InvalidTokenError as error:
    # type(x).__name__ is the name of x's class.
    name = type(error).__name__
    kind = jwt.InvalidTokenError
    print(name, isinstance(error, kind))
```

Output:

```text
InvalidSubjectError True
```

Invalid subject error, true. So we store the id as a string, and turn it back into an int when we read it. And because every kind of token error is an invalid token error, one except catches them all.

## Workbase: what this lecture adds

### `check_token.py`: checks Workbase's token functions

```python
# path: fastapi-in-14-days/practice/day-08/02-creating-and-reading-tokens/check_token.py
from app.core.security import create_access_token
from app.core.security import decode_access_token

token = create_access_token(7)
print(token.count("."))
print(decode_access_token(token))
print(decode_access_token(token + "x"))
```

### `app/core/security.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/security.py
from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from app.core.config import settings

ALGORITHM = "HS256"

_password_hash = PasswordHash.recommended()

def hash_password(password: str) -> str:
    """A salted hash of the password."""
    return _password_hash.hash(password)

def verify_password(
    password: str, hashed_password: str
) -> bool:
    """Does the password match the hash?"""
    # verify(password, hash) checks it against the hash.
    return _password_hash.verify(
        password, hashed_password
    )
# Used when a login names an email that does not exist, so that case takes as long as a wrong password.
DUMMY_HASH = hash_password("not-a-real-password")

def create_access_token(user_id: int) -> str:
    """A signed token that names the user."""
    minutes = settings.access_token_expire_minutes
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm=ALGORITHM,
    )

def decode_access_token(token: str) -> int | None:
    """The user id in the token, or None."""

    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[ALGORITHM],
        )
        return int(payload["sub"])
    except (
        jwt.InvalidTokenError,
        KeyError,
        ValueError,
    ):
        return None
```

## Validate

```bash
PYTHONPATH=. python practice/day-08/02-creating-and-reading-tokens/check_token.py
```

Expected:

```text
2
7
None
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Always pass algorithms when decoding | `jwt.exceptions.DecodeError: It is required that you pass in a value for the "algorithms" a` | `data = jwt.decode(token, key)` | `# path: fastapi-in-14-days/practice/day-08/02-creating-and-reading-tokens/algorithms_bug.py`<br>`data = jwt.decode(`<br>`token, key, algorithms=["HS256"]`<br>`)` |
| Catch InvalidTokenError, the parent of every token error | `jwt.exceptions.DecodeError: Not enough segments` | `except jwt.ExpiredSignatureError:` | `# path: fastapi-in-14-days/practice/day-08/02-creating-and-reading-tokens/except_bug.py`<br>`except jwt.InvalidTokenError:` |

## Exercise

**Back to an int** (`exercise_1_round_trip.py`)

- Given: the key and HS256
- Task: encode a token whose sub is the string of 42, decode it, and print the user id as an int and the name of its type
- Expected: `42 / int` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-08/02-creating-and-reading-tokens/exercise_1_round_trip.py
import jwt

key = "a-secret-key-for-this-example-only-32b"
token = jwt.encode({"sub": str(42)}, key, "HS256")
ALLOWED = ["HS256"]
data = jwt.decode(token, key, algorithms=ALLOWED)
user_id = int(data["sub"])
print(user_id)
print(type(user_id).__name__)
```

</details>

## Recap

1. **Why do we pass algorithms when decoding?**
   So the token can't choose its own algorithm. Only ours is accepted.
2. **What happens to a token after exp?**
   decode refuses it, and decode access token returns None.
3. **Why does decode access token return None for every kind of failure?**
   The rest of the app needs one answer: no valid user. The details don't matter to it.

## Try it

In a Python shell, decode a Workbase token with jwt dot decode and verify signature switched off in its options. Read the payload: that's what anyone holding the token can see.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
