# Checkpoints

For each day, the exact commands that prove the day is complete.
The instructor adds one entry per day as the reference build is made.

## Day 1

```bash
source .venv/bin/activate
uvicorn app.main:app --reload
curl -s http://127.0.0.1:8000/health                                   # {"status":"ok"}
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/docs    # 200
APP_NAME="Test API" uvicorn app.main:app --port 8001                   # title becomes "Test API" in /docs
```

## Day 2

```bash
source .venv/bin/activate
uvicorn app.main:app --reload
curl -s http://127.0.0.1:8000/projects                                                                  # []
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'   # 201
curl -s -o /dev/null -w "%{http_code}\n" -X DELETE http://127.0.0.1:8000/projects/1                     # 204
```

## Day 3

```bash
source .venv/bin/activate
python -m pytest -q                                                                                      # 5 passed
uvicorn app.main:app --reload
curl -s -w "\n%{http_code}\n" -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "ab"}'   # 422
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'                     # no internal_note
```

## Day 4

```bash
source .venv/bin/activate
rm -f workbase.db && alembic upgrade head                 # builds the database from empty
python -m pytest -q                                       # 5 passed, workbase.db untouched
uvicorn app.main:app --reload
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
# stop the server, start it again:
curl -s http://127.0.0.1:8000/projects                    # the project is still there
```

## Day 5

```bash
source .venv/bin/activate
rm -f workbase.db && alembic upgrade head                 # builds all five tables
python -m pytest -q                                       # 9 passed
uvicorn app.main:app --reload
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -X POST http://127.0.0.1:8000/projects/1/tasks -H "Content-Type: application/json" -d '{"title": "Write spec"}'
curl -s http://127.0.0.1:8000/projects/1                  # the task is nested in the project
```

## Day 6

```bash
source .venv/bin/activate
python -m pytest -q                                       # 18 passed
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -X POST http://127.0.0.1:8000/projects -H "Content-Type: application/json" -d '{"name": "Alpha"}'
curl -s -X POST http://127.0.0.1:8000/projects/1/tasks -H "Content-Type: application/json" -d '{"title": "One"}'
curl -s -X PATCH http://127.0.0.1:8000/tasks/1 -H "Content-Type: application/json" -d '{"status": "in_progress"}'
curl -s http://127.0.0.1:8000/projects/1/tasks            # the updated task
```

## Day 7

```bash
source .venv/bin/activate
python -m pytest -q                                       # 22 passed
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
curl -s -X POST http://127.0.0.1:8000/auth/register -H "Content-Type: application/json" -d '{"email": "ana@example.com", "full_name": "Ana Silva", "password": "s3cret-pass"}'   # 201, no password in the response
# registering the same email again returns 409
```

## Day 8

```bash
source .venv/bin/activate
cp .env.example .env     # then put a real random SECRET_KEY in .env (see the lesson)
python -m pytest -q                                       # 29 passed
rm -f workbase.db && alembic upgrade head
uvicorn app.main:app --reload
# register, log in (POST /auth/login with username=<email>&password=...), then:
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/users/me
curl -s -w "\n%{http_code}\n" http://127.0.0.1:8000/projects     # 401 without a token
```

## Day 9

```bash
source .venv/bin/activate
rm -f workbase.db && alembic upgrade head
python -m pytest -q                                       # 44 passed
uvicorn app.main:app --reload
source scripts/dev-users.sh                               # sets $ANA, $BOB and $CAROL
call $ANA POST /workspaces '{"name": "Acme"}'             # 201, role owner
call $BOB GET /workspaces/1                               # 404: Bob is not a member
call $ANA POST /workspaces/1/members '{"email": "bob@example.com"}'
call $BOB POST /workspaces/1/projects '{"name": "Alpha"}' # 201
call $BOB DELETE /projects/1                              # 403: only owners delete
```

## Day 10

```bash
source .venv/bin/activate
rm -f workbase.db && alembic upgrade head
python -m pytest -q                                       # 57 passed
uvicorn app.main:app --reload
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}'
call $ANA GET /workspaces/99                              # {"error":{"code":"not_found",...}}
call $ANA POST /workspaces '{"name": ""}'                 # {"error":{"code":"validation_error",...,"details":[...]}}
```

## Day 11

```bash
source .venv/bin/activate
rm -f workbase.db && alembic upgrade head
python -m pytest -q                                       # 68 passed
uvicorn app.main:app --reload
source scripts/dev-users.sh
seed_tasks                                                # a workspace with four tasks
page_summary $ANA '/projects/1/tasks?status=todo&sort=due_date&limit=2&offset=0'   # total=3 titles=Fix login bug,Review login page
```

## Day 12

```bash
source .venv/bin/activate
rm -f workbase.db && alembic upgrade head
python -m pytest -q                                       # 78 passed
uvicorn app.main:app --reload                             # request lines appear in this terminal
source scripts/dev-users.sh
call $ANA POST /workspaces '{"name": "Acme"}'
call $ANA POST /workspaces/1/projects '{"name": "Alpha"}'
call $ANA POST /projects/1/tasks '{"title": "Write spec"}'
call $ANA PATCH /tasks/1 '{"status": "done"}'
sleep 1; activity_summary $ANA /workspaces/1/activity     # total=2 actions=task.completed:Write spec,task.created:Write spec
```

## Day 13

```bash
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q --durations=5                         # 94 passed, fast
python -m pytest -q --cov=app --cov-report=term-missing   # TOTAL 100%
python -m pytest -q --cov=app --cov-fail-under=100        # exit code 0
python -m pytest -q -k expired                            # 1 passed, 93 deselected
```

## Day 14

```bash
source .venv/bin/activate
python -m pytest -q                                       # 101 passed
bash scripts/verify-clean-clone.sh                        # ends with "Clean clone check passed"
uvicorn app.main:app --reload                             # then open http://127.0.0.1:8000/docs
```
