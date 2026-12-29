# Day 7, Lecture 1: Why we hash passwords, and how

*FastAPI in 14 Days · Day 7 · FastAPI 0.166.0 on Python 3.13 or later · Watch the lecture first, then keep this open while you practise.*

> Store passwords only as slow, salted hashes, made and checked with pwdlib's Argon2.

## Key ideas

- A fast hash such as SHA-256 gives the same output for the same password: one leaked table cracks them all.
- `PasswordHash.recommended()` uses Argon2id: slow on purpose, with a random salt in every hash.
- A hash stores its own algorithm, cost and salt: it starts with `$argon2id$`.
- Never compare two hashes: use `verify(password, hash)`, password first.
- Workbase's `hash_password` and `verify_password` live in `app/core/security.py`.

## Commands

```bash
mkdir -p practice/day-07/01-why-we-hash-passwords
pip show pwdlib | grep Version
pip show email-validator | grep Version
python practice/day-07/01-why-we-hash-passwords/example_d07_l01_01.py
python practice/day-07/01-why-we-hash-passwords/example_d07_l01_02.py
python practice/day-07/01-why-we-hash-passwords/compare_bug.py
python practice/day-07/01-why-we-hash-passwords/order_bug.py
python practice/day-07/01-why-we-hash-passwords/exercise_1_same_password.py
PYTHONPATH=. python practice/day-07/01-why-we-hash-passwords/check_hash.py
```

## Examples

### `example_d07_l01_01.py`: a fast hash repeats itself; a password hash is salted

```python
# path: fastapi-in-14-days/practice/day-07/01-why-we-hash-passwords/example_d07_l01_01.py
import hashlib
from pwdlib import PasswordHash

PASSWORD = b"correct horse"

# hashlib.sha256(b).hexdigest(): b's hash, as text.
first = hashlib.sha256(PASSWORD).hexdigest()
second = hashlib.sha256(PASSWORD).hexdigest()
print(first == second)

# PasswordHash.recommended() hashes with Argon2id.
password_hash = PasswordHash.recommended()

# password_hash.hash(p) gives a salted hash of p.
one = password_hash.hash("correct horse")
two = password_hash.hash("correct horse")
print(one == two)
```

Output:

```text
True
False
```

True, then False. SHA-256 always gives the same result for the same input, so an attacker can work out the hashes of a million common passwords once, and look yours up. Argon2 mixes in a random salt every time, so two users with the same password get different hashes, and that lookup table is useless.

### `example_d07_l01_02.py`: a password hash stores its own algorithm, cost and salt

```python
# path: fastapi-in-14-days/practice/day-07/01-why-we-hash-passwords/example_d07_l01_02.py
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
hashed = password_hash.hash("correct horse")
parts = hashed.split("$")
print(parts[1], parts[2], parts[3])
print(len(parts))
```

Output:

```text
argon2id v=19 m=65536,t=3,p=4
6
```

argon2id, version nineteen, then the costs: sixty four megabytes of memory, three passes, four lanes. Then come the salt and the hash itself, six parts in all. To check a login, we read the salt and costs from the stored hash, hash the attempt the same way, and compare. We never need the original password, and we can't get it back.

## Workbase: what this lecture adds

### `check_hash.py`: checks Workbase's hashing functions

```python
# path: fastapi-in-14-days/practice/day-07/01-why-we-hash-passwords/check_hash.py
from app.core.security import hash_password
from app.core.security import verify_password

hashed = hash_password("correct horse")
print(hashed.startswith("$argon2id$"))
print(verify_password("correct horse", hashed))
print(verify_password("wrong", hashed))
print(hashed == hash_password("correct horse"))
```

### `app/core/security.py`: as it stands at the end of this lecture

```python
# path: fastapi-in-14-days/app/core/security.py
from pwdlib import PasswordHash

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
```

## Validate

```bash
PYTHONPATH=. python practice/day-07/01-why-we-hash-passwords/check_hash.py
```

Expected:

```text
True
True
False
False
```

## Bug fixes

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Never compare two password hashes: use verify | `False` | `return password_hash.hash(attempt) == stored` | `# path: fastapi-in-14-days/practice/day-07/01-why-we-hash-passwords/compare_bug.py`<br>`return password_hash.verify(attempt, stored)` |
| Verify takes the password first, then the hash | `pwdlib.exceptions.UnknownHashError: This hash can't be identified. Make sure it's valid an` | `return password_hash.verify(stored, attempt)` | `# path: fastapi-in-14-days/practice/day-07/01-why-we-hash-passwords/order_bug.py`<br>`return password_hash.verify(attempt, stored)` |

## Exercise

**Salted hashes** (`exercise_1_same_password.py`)

- Given: Ana and Ben both choose the password tulip
- Task: hash it once for each, print whether the two hashes differ, then whether each one verifies
- Expected: `True / True / True` (each ` / ` is a new line)

<details><summary>The solution from the lecture</summary>

```python
# path: fastapi-in-14-days/practice/day-07/01-why-we-hash-passwords/exercise_1_same_password.py
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()
ana = password_hash.hash("tulip")
ben = password_hash.hash("tulip")
print(ana != ben)
print(password_hash.verify("tulip", ana))
print(password_hash.verify("tulip", ben))
```

</details>

## Recap

1. **Why is SHA-256 a bad choice for passwords, even though it's a strong hash?**
   It's fast. An attacker with a stolen database can try billions of guesses a second.
2. **What's a salt, and what problem does it solve?**
   Random data mixed into each hash, so equal passwords get different hashes and lookup tables don't work.
3. **How can the server check a login without ever knowing the password?**
   It hashes the attempt with the salt and costs stored in the hash, and compares.

## Try it

Run example zero two twice and compare the salts in the two outputs.

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
