# Bug fixes in FastAPI in 14 Days

Every bug the lectures plant on purpose, with what you see, the wrong line and the fix, in course order.


## [Day 1, Lecture 1: The virtual environment and the packages](day-01-lecture-01-virtual-environment-and-packages.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A pin uses two equals signs, so splitting on one gives three pieces | `ValueError: too many values to unpack (expected 2, got 3)` | `name, pinned = line.split("=")` | `name, pinned = line.split("==")` |
| Strings compare letter by letter, so 0.166.0 looks older than 0.99.0 | `False` | `print(have > need)` | `print(as_numbers(have) > as_numbers(need))` |

## [Day 1, Lecture 2: Project structure and your first app](day-01-lecture-02-project-structure-and-first-app.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A route path must start with a slash | `health` | `@app.get("health")` | `@app.get("/health")` |
| Without return, a function gives back None | `/health None` | `{"status": "ok"}` | `return {"status": "ok"}` |

## [Day 1, Lecture 3: Running the server and the automatic docs](day-01-lecture-03-running-the-server-and-the-docs.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A typo in the path gives 404, not the app's answer | `urllib.error.HTTPError: HTTP Error 404: Not Found` | `url = "http://127.0.0.1:8000/healthz"` | `url = "http://127.0.0.1:8000/health"` |
| Uvicorn's import string needs a colon between module and name | `uvicorn.importer.ImportFromStringError: Import string "json.dumps" must be in format "<mod` | `found = import_from_string("json.dumps")` | `found = import_from_string("json:dumps")` |

## [Day 1, Lecture 4: Configuration with settings](day-01-lecture-04-configuration-with-settings.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The variable's name must match the field, underscore included | `Demo` | `os.environ["APPNAME"] = "Workbase API"` | `os.environ["APP_NAME"] = "Workbase API"` |
| A setting that can't be converted stops the program at start-up | `    For further information visit https://errors.pydantic.dev/2.14/v/int_parsing` | `os.environ["PAGE_SIZE"] = "fifty"` | `os.environ["PAGE_SIZE"] = "50"` |

## [Day 2, Lecture 1: Routers and your first list endpoint](day-02-lecture-01-routers-and-the-first-list.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A router does nothing until the app includes it | `404` |  | `app.include_router(router)` |
| A router's prefix must start with a slash | `AssertionError: A path prefix must start with '/'` | `router = APIRouter(prefix="notes")` | `router = APIRouter(prefix="/notes")` |

## [Day 2, Lecture 2: Path parameters and 404 errors](day-02-lecture-02-path-parameters-and-404.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The function's parameter must have the same name as the path's | `422` | `def read_item(id: int) -> dict:` | `def read_item(item_id: int) -> dict:` |
| Returning an error message still answers 200 | `200` | `return {"detail": "Item not found"}` | `raise HTTPException(404, "Item not found")` |

## [Day 2, Lecture 3: Request bodies and creating projects](day-02-lecture-03-request-bodies-and-creating.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A route answers 200 unless you choose another code | `200` | `@app.post("/notes")` | `@app.post("/notes", status_code=201)` |
| A model is not a dictionary: read fields with a dot | `TypeError: 'NoteIn' object is not subscriptable` | `print(note["text"])` | `print(note.text)` |

## [Day 2, Lecture 4: Replacing and deleting, and removing repetition](day-02-lecture-04-replacing-deleting-and-repetition.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A 204 response must not have a body | `AssertionError: Status code 204 must not have a response body` | `def delete_item(item_id: int) -> dict:` | `def delete_item(item_id: int) -> None:` |
| The body's keys must match the model's fields | `{'detail': [{'type': 'missing', 'loc': ['body', 'name'], 'msg': 'Field required', 'input':` | `body = {"title": "pencil"}` | `body = {"name": "pencil"}` |

## [Day 2, Lecture 5: Query parameters](day-02-lecture-05-query-parameters.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| An unknown query parameter is ignored, silently | `[0, 1, 2]` | `print(client.get("/numbers?max=2").json())` | `print(client.get("/numbers?limit=2").json())` |
| [limit:] skips the first items; [:limit] keeps them | `[2, 3, 4, 5, 6, 7, 8, 9]` | `return list(range(10))[limit:]` | `return list(range(10))[:limit]` |

## [Day 3, Lecture 1: Separate schemas for create, update and read](day-03-lecture-01-schemas-for-create-update-read.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Without exclude_unset, unsent fields overwrite the stored ones with None | `None` | `sent = changes.model_dump()` | `sent = changes.model_dump(exclude_unset=True)` |
| Every field of an update model needs a default | `422` | `name: str` | `name: str \| None = None` |

## [Day 3, Lecture 2: Field constraints, enums and query limits](day-03-lecture-02-constraints-enums-and-limits.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The enum's values are exactly what clients must send | `    For further information visit https://errors.pydantic.dev/2.14/v/enum` | `active = "Active"`<br>`archived = "Archived"` | `active = "active"`<br>`archived = "archived"` |
| Ge is the minimum and le the maximum | `422` | `Limit = Annotated[int, Query(ge=5, le=1)]` | `Limit = Annotated[int, Query(ge=1, le=5)]` |

## [Day 3, Lecture 3: Response models and hiding internal data](day-03-lecture-03-response-models.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Without a response model, everything you return is sent | `['id', 'name', 'password']` | `@app.get("/user")` | `@app.get("/user", response_model=UserRead)` |
| A list endpoint needs list[...] as its response model | `    GET /users` | `@app.get("/users", response_model=UserRead)` | `@app.get("/users", response_model=list[UserRead])` |

## [Day 3, Lecture 4: Your first tests with pytest](day-03-lecture-04-first-tests-with-pytest.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Pytest only runs functions whose names start with test_ | `exit code 5` | `def check_addition():` | `def test_addition():` |
| When a test fails, read which side is wrong: the code or the test | `exit code 1` | `assert response.status_code == 200` | `assert response.status_code == 201` |

## [Day 4, Lecture 1: The database connection](day-04-lecture-01-the-database-connection.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| SQLite refuses to share a connection between threads unless check_same_thread is False | `SQLite objects created in a th` | `"demo.db"` | `"demo.db", check_same_thread=False` |
| Without try/finally, a failure skips the cleanup | `False` | `yield SESSION`<br>`closed.append(True)` | `try:`<br>`yield SESSION`<br>`finally:`<br>`closed.append(True)` |

## [Day 4, Lecture 2: The Project model](day-04-lecture-02-the-project-model.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Every model needs __tablename__ | `sqlalchemy.exc.InvalidRequestError: Class <class '__main__.Tag'> does not have a __table__` |  | `__tablename__ = "tags"` |
| Every table needs a primary key | `sqlalchemy.exc.ArgumentError: Mapper Mapper[Tag(tags)] could not assemble any primary key ` | `nullable=False` | `primary_key=True` |

## [Day 4, Lecture 3: Migrations with Alembic](day-04-lecture-03-migrations-with-alembic.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Base only knows the models that have been imported |  |  | `import app.models` |
| SQLite silently creates a new, empty file for a wrong path |  | `engine = create_engine("sqlite:///./workbas.db")` | `engine = create_engine("sqlite:///./workbase.db")` |

## [Day 4, Lecture 4: Using the database in your endpoints](day-04-lecture-04-database-in-the-endpoints.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Nothing is saved until you commit | `0` |  | `session.commit()` |
| A session must come from a dependency | `fastapi.exceptions.FastAPIError: Invalid args for response field! Hint: check that <class ` | `db: Session,` | `db: Session = Depends(),` |

## [Day 4, Lecture 5: Tests on a temporary database](day-04-lecture-05-tests-on-a-temporary-database.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The override's key is the original dependency | `real` | `overrides[test_source] = test_source` | `overrides[get_source] = test_source` |
| Clear the overrides when a test is done | `test` |  | `app.dependency_overrides.clear()` |

## [Day 5, Lecture 1: Foreign keys and naming conventions for SQLite](day-05-lecture-01-foreign-keys-and-naming.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The event is called connect | `sqlalchemy.exc.InvalidRequestError: No such event 'connected' for target 'Engine(sqlite://` | `event.listen(engine, "connected", on_connect)` | `event.listen(engine, "connect", on_connect)` |
| The convention's keys are short codes: fk, uq, ix, ck, pk | `[None]` | `convention = {"foreign_key": FK}` | `convention = {"fk": FK}` |

## [Day 5, Lecture 2: The models and their relationships](day-05-lecture-02-models-and-relationships.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Back_populates names the attribute on the other class | `sqlalchemy.exc.InvalidRequestError: Mapper 'Mapper[Task(tasks)]' has no property 'projects` | `back_populates="projects"` | `back_populates="project"` |
| Without a cascade, SQLAlchemy tries to keep the children and empty their foreign key | `(Background on this error at: https://sqlalche.me/e/21/gkpj)` |  | `cascade="all, delete-orphan",` |

## [Day 5, Lecture 3: The migration](day-05-lecture-03-the-migration.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Alembic's settings live in alembic.ini | `alembic.util.exc.CommandError: No 'script_location' key found in configuration.` | `config = Config("alembic.cfg")` | `config = Config("alembic.ini")` |
| Head is the newest migration, base is before the first | `AttributeError: 'NoneType' object has no attribute 'doc'` | `newest = script.get_revision("base")` | `newest = script.get_revision("head")` |

## [Day 5, Lecture 4: Tasks in the API, and relationships in responses](day-05-lecture-04-tasks-and-nested-responses.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A relationship must be loaded while the session is open | `sqlalchemy.orm.exc.DetachedInstanceError: Parent instance <Project at 0x7fe9ebc6ed50> is n` | `query = select(Project)` | `query = select(Project).options(`<br>`selectinload(Project.tasks)` |
| Every nested schema needs from_attributes too | `    For further information visit https://errors.pydantic.dev/2.14/v/model_type` |  |  |

## [Day 5, Lecture 5: Foreign keys, cascades and tests](day-05-lecture-05-foreign-keys-cascades-and-tests.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| An expected error must be wrapped in pytest.raises | `exit code 1` | `int("five")` | `with pytest.raises(ValueError):`<br>`int("five")` |
| A test asks for a fixture by its exact name | `exit code 1` | `def test_db(session):`<br>`assert session == "session"` | `def test_db(db):`<br>`assert db == "session"` |

## [Day 6, Lecture 1: Dependencies that fetch a record or return 404](day-06-lecture-01-dependencies-that-fetch-or-404.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A dependency's parameters follow the same rules as a route's | `422` | `def get_item_or_404(id: int) -> str:`<br>`if id not in items:`<br>`return items[id]` | `def get_item_or_404(item_id: int) -> str:`<br>`if item_id not in items:`<br>`return items[item_id]` |
| A dependency must raise, not return None, when the record is missing | `AttributeError: 'NoneType' object has no attribute 'upper'` | `return None` | `raise HTTPException(404, "Item not found")` |

## [Day 6, Lecture 2: A router for tasks](day-06-lecture-02-a-router-for-tasks.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Filter_by uses the model's attribute names | `sqlalchemy.exc.InvalidRequestError: None of the FROM clause entities have a property "proj` | `query = select(Task).filter_by(project=1)` | `query = select(Task).filter_by(project_id=1)` |
| Without a prefix, each path must start with a slash | `404` | `@router.get("tasks/{task_id}")` | `@router.get("/tasks/{task_id}")` |

## [Day 6, Lecture 3: Read, update and delete a task](day-06-lecture-03-read-update-delete-a-task.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Str | None lets a client erase a required field | `True` | `title: str \| None = None` | `title: str = None` |
| A delete is a change too: commit it | `1` |  |  |

## [Day 6, Lecture 4: Validating relationships, and a bug from Day 3](day-06-lecture-04-validating-relationships-and-a-bug.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Check for None with is not None, not with truthiness | `ok` | `if assignee_id and unknown:` | `if assignee_id is not None and unknown:` |

## [Day 6, Lecture 5: Tests for the Tasks API](day-06-lecture-05-tests-for-the-tasks-api.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A helper should return exactly what its callers need | `exit code 1` | `return client.post("/notes").json()` | `return client.post("/notes").json()["id"]` |
| Parametrize's name must match the test's parameter | `exit code 2` | `@pytest.mark.parametrize("value", ["", "x"])` | `@pytest.mark.parametrize("text", ["", "x"])` |

## [Day 7, Lecture 1: Why we hash passwords, and how](day-07-lecture-01-why-we-hash-passwords.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Never compare two password hashes: use verify | `False` | `return password_hash.hash(attempt) == stored` | `return password_hash.verify(attempt, stored)` |
| Verify takes the password first, then the hash | `pwdlib.exceptions.UnknownHashError: This hash can't be identified. Make sure it's valid an` | `return password_hash.verify(stored, attempt)` | `return password_hash.verify(attempt, stored)` |

## [Day 7, Lecture 2: Registration schemas](day-07-lecture-02-registration-schemas.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Field_validator names a field exactly | `For further information visit https://errors.pydantic.dev/2.14/u/decorator-missing-field` | `@field_validator("Email")` | `@field_validator("email")` |
| A validator must return the value | `None` | `value.lower()` | `return value.lower()` |

## [Day 7, Lecture 3: The register endpoint and duplicate emails](day-07-lecture-03-the-register-endpoint.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| After IntegrityError, roll back before using the session again | `(Background on this error at: https://sqlalche.me/e/21/gkpj) (Background on this error at:` |  | `session.rollback()` |
| Response_model filters out everything it doesn't declare | `True` | `@app.post("/register")` | `@app.post("/register", response_model=UserRead)` |

## [Day 7, Lecture 4: Tests for registration](day-07-lecture-04-tests-for-registration.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Assert the exact prefix: argon2id | `exit code 1` | `assert hashed.startswith("$argon2$")` | `assert hashed.startswith("$argon2id$")` |
| Search the response's text, not a method | `exit code 1` | `assert "hashed_password" not in response.json` | `assert "hashed_password" not in response.text` |

## [Day 8, Lecture 1: How tokens work, and a secret key](day-08-lecture-01-how-tokens-work.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A JWT's parts are base64 without padding | `binascii.Error: Incorrect padding` | `data = base64.urlsafe_b64decode(payload)` | `data = base64.urlsafe_b64decode(payload + "==")` |
| Match the placeholder's start, not one exact value | `False` | `if value == "change-me":` | `if value.startswith("change-me"):` |

## [Day 8, Lecture 2: Creating and reading tokens](day-08-lecture-02-creating-and-reading-tokens.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Always pass algorithms when decoding | `jwt.exceptions.DecodeError: It is required that you pass in a value for the "algorithms" a` | `data = jwt.decode(token, key)` | `data = jwt.decode(`<br>`token, key, algorithms=["HS256"]`<br>`)` |
| Catch InvalidTokenError, the parent of every token error | `jwt.exceptions.DecodeError: Not enough segments` | `except jwt.ExpiredSignatureError:` | `except jwt.InvalidTokenError:` |

## [Day 8, Lecture 3: The login endpoint](day-08-lecture-03-the-login-endpoint.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Always run the slow verify, even for an unknown email | `False` | `if stored is None:`<br>`return False`<br>`return password_hash.verify(password, stored)` | `hashed = stored or DUMMY_HASH`<br>`ok = password_hash.verify(password, hashed)`<br>`return stored is not None and ok` |
| Lowercase the email at login, as at registration | `False` | `return users.get(username)` | `return users.get(username.lower())` |

## [Day 8, Lecture 4: Protecting the API with get_current_user](day-08-lecture-04-protecting-the-api.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A dependencies list holds Depends(...), not bare functions | `AttributeError: 'function' object has no attribute 'dependency'` | `GUARD = [require_key]` | `GUARD = [Depends(require_key)]` |
| The header is Bearer, a space, then the token | `401` | `headers = {"Authorization": "abc"}` | `headers = {"Authorization": "Bearer abc"}` |

## [Day 8, Lecture 5: Tests with a logged-in user](day-08-lecture-05-tests-with-a-logged-in-user.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A fixture gives the test what it returns | `exit code 1` | `TestClient(app, headers=headers)` | `return TestClient(app, headers=headers)` |
| A test that something is refused needs the anonymous client | `exit code 1` | `def test_vault_requires_a_token(auth_client):`<br>`response = auth_client.get("/vault")` | `def test_vault_requires_a_token(client):`<br>`response = client.get("/vault")` |

## [Day 9, Lecture 1: Workspaces, and a dependency that checks membership](day-09-lecture-01-workspaces-and-membership.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| An outsider gets the same 404 whether or not the workspace exists | `True` | `raise HTTPException(403, "Not a member")` |  |
| The creator's owner membership is saved with the workspace | `[]` | `print(my_workspaces("ana"))` | `owner = (workspace_id, user, "owner")`<br>`memberships.append(owner)`<br>`print(my_workspaces("ana"))  # ['Acme']` |

## [Day 9, Lecture 2: Members, roles and the last owner](day-09-lecture-02-members-roles-and-the-last-owner.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The last owner is when the count is one, before removing | `204` | `if user in owners and len(owners) == 0:` | `if user in owners and len(owners) == 1:` |
| Compare with the enum member, not a hand-typed string | `False` | `return role == "Owner"` | `return role == Role.owner` |

## [Day 9, Lecture 3: A workspace on every project: the migration](day-09-lecture-03-a-workspace-on-every-project.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| In SQL, test for NULL with IS NULL, never = NULL | `2` | `" where workspace_id = null"` | `" where workspace_id is null"` |
| Mapped[int | None] makes a nullable column | `False` | `workspace_id: Mapped[int \| None] = (` | `workspace_id: Mapped[int] = (` |

## [Day 9, Lecture 4: Scoping projects and tasks to a workspace](day-09-lecture-04-scoping-projects-and-tasks.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Every lookup includes the user's membership | `True` |  | `team = members[project["workspace_id"]]`<br>`if user not in team:`<br>`return None` |
| The assignee must be a member of the workspace, not just a user | `True` | `return assignee_id in users` | `return assignee_id in members[workspace_id]` |

## [Day 9, Lecture 5: Tests for who may do what](day-09-lecture-05-tests-for-who-may-do-what.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A factory fixture returns the function, without calling it | `exit code 1` | `return _make()` | `return _make` |
| Every test user needs an email of its own | `exit code 1` | `bob = make_client("tester@example.com")` | `bob = make_client("bob@example.com")` |

## [Day 10, Lecture 1: The comments table](day-10-lecture-01-the-comments-table.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Without the cascade, SQLAlchemy tries to orphan the comments | `(Background on this error at: https://sqlalche.me/e/21/gkpj)` |  | `cascade="all, delete-orphan",` |
| Back_populates names the attribute on the other side | `sqlalchemy.exc.InvalidRequestError: Mapper 'Mapper[Task(tasks)]' has no property 'comment'` | `back_populates="comment"` | `back_populates="comments"` |

## [Day 10, Lecture 2: Comment endpoints, and never trusting the request body](day-10-lecture-02-comment-endpoints.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The author always comes from the token, never the body | `1` | `author = data.author_id or user_id` | `author = user_id` |
| A router does nothing until the app includes it | `404` |  | `app.include_router(router)` |

## [Day 10, Lecture 3: One error format everywhere](day-10-lecture-03-one-error-format.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Register for Starlette's HTTPException, the one routing raises | `False` | `@app.exception_handler(HTTPException)` | `@app.exception_handler(StarletteHTTPException)` |
| A handler must pass the exception's headers on | `None` |  | `headers=exc.headers,` |

## [Day 10, Lecture 4: Errors nobody planned for](day-10-lecture-04-errors-nobody-planned-for.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A 500 never includes the exception's message | `True` | `error["message"] = str(exc)` | `error["message"] = "Internal server error"` |
| Raise_server_exceptions=False, to see the client's view of a crash | `RuntimeError: secret internal detail` | `client = TestClient(app)` | `client = TestClient(`<br>`app, raise_server_exceptions=False`<br>`)` |

## [Day 10, Lecture 5: Tests for comments](day-10-lecture-05-tests-for-comments.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A set ignores order: compare lists | `exit code 0` | `bodies = {c["body"] for c in list_comments()}`<br>`assert bodies == {"First", "Second"}` | `bodies = [c["body"] for c in list_comments()]`<br>`assert bodies == ["First", "Second"]` |
| An empty list equals [], not 0 | `exit code 1` | `assert remaining_comments() == 0` | `assert remaining_comments() == []` |

## [Day 11, Lecture 1: Pagination](day-11-lecture-01-pagination.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Cap the limit, so nobody can ask for a million rows | `False` | `int, Query(ge=1)` | `int, Query(ge=1, le=100)` |
| The total counts every matching item, not the page | `2` | `return {"items": page, "total": len(page)}` | `return {"items": page, "total": len(items)}` |

## [Day 11, Lecture 2: Filtering and searching](day-11-lecture-02-filtering-and-searching.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Where returns a new query: keep it | `3` | `query.where(tasks.c.status == status)` | `query = query.where(tasks.c.status == status)` |
| Autoescape=True: a % in the search is a %, not a wildcard | `2` | `"50%"` | `"50%", autoescape=True` |

## [Day 11, Lecture 3: Sorting](day-11-lecture-03-sorting.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Order_by(*columns): unpack the tuple | `sqlalchemy.exc.ArgumentError: ORDER BY expression expected, got (<sqlalchemy.sql.elements.` | `query = select(tasks).order_by(ORDER)` | `query = select(tasks).order_by(*ORDER)` |
| Tasks without a date go last: nulls_last() | `Deploy` | `due.asc(),` | `due.asc().nulls_last(),` |

## [Day 11, Lecture 4: Tests for lists](day-11-lecture-04-tests-for-lists.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Loop over the envelope's items, not the envelope | `exit code 1` | `items = response` | `items = response["items"]` |
| The page size is len(page['items']) | `exit code 1` | `assert len(page) == 2` | `assert len(page["items"]) == 2` |

## [Day 12, Lecture 1: Work that can wait, and the activity table](day-12-lecture-01-work-that-can-wait.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Add_task(function, arguments): don't call the function yourself | `TypeError: the first argument must be callable` | `background.add_task(write("task.created"))` | `background.add_task(write, "task.created")` |
| Index=True on the column you filter by | `0` | `Column("workspace_id", Integer),` | `Column("workspace_id", Integer, index=True),` |

## [Day 12, Lecture 2: Recording activity in the background](day-12-lecture-02-recording-activity.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Decide 'just completed' before changing the task | `[]` | `just_done = done and task.status != "done"` | `was_done = task.status == "done"`<br>`just_done = done and not was_done` |
| A feed is newest first: descending | `task.created` |  | `reverse=True,` |

## [Day 12, Lecture 3: Logging](day-12-lecture-03-logging.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Log request.url.path, never the full URL | `True` | `url = request.url` | `url = request.url.path` |
| Disable_existing_loggers: False keeps loggers made earlier |  |  | `"disable_existing_loggers": False,` |

## [Day 12, Lecture 4: CORS](day-12-lecture-04-cors.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Never allow every origin on an API with real users | `True` | `allow_origins=["*"],` | `allow_origins=["http://localhost:3000"],` |
| A list setting must be JSON | `pydantic_settings.exceptions.SettingsError: error parsing value for field "cors_origins" f` | `os.environ["CORS_ORIGINS"] = ORIGIN` | `os.environ["CORS_ORIGINS"] = f'["{ORIGIN}"]'` |

## [Day 12, Lecture 5: Tests for background work, logs and CORS](day-12-lecture-05-tests-for-background-logs-and-cors.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Capture at the level of the line you test | `exit code 1` | `with caplog.at_level(logging.WARNING, "shop"):` | `with caplog.at_level(logging.INFO, "shop"):` |
| GetMessage() fills in the arguments; msg is the template | `exit code 1` | `assert record.msg == "sold apples"` | `assert record.getMessage() == "sold apples"` |

## [Day 13, Lecture 1: Measure first, then speed up](day-13-lecture-01-measure-then-speed-up.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Autouse=True applies a fixture to every test | `exit code 1` | `@pytest.fixture` | `@pytest.fixture(autouse=True)` |
| Monkeypatch undoes its change; a change by hand leaks into later tests | `exit code 1` | `def test_a_cheap():`<br>`setattr(cfg, "hashing", "cheap")` | `def test_a_cheap(monkeypatch):`<br>`monkeypatch.setattr(cfg, "hashing", "cheap")` |

## [Day 13, Lecture 2: Reading a coverage report](day-13-lecture-02-reading-coverage.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Covered is not tested: a test needs an assert | `exit code 0` | `grade(30)` | `assert grade(30) == "fail"` |
| An untested branch hides its bugs: test every branch | `exit code 0` |  | `def test_fail():`<br>`assert grade(20) == "fail"` |

## [Day 13, Lecture 3: Closing the gaps, feature by feature](day-13-lecture-03-closing-the-gaps.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Match is a case-sensitive search in the message | `exit code 1` | `pattern = "secret key"` | `pattern = "SECRET_KEY"` |
| A generator's cleanup runs only when it's closed | `exit code 1` |  | `generator.close()` |

## [Day 13, Lecture 4: Running the tests you need](day-13-lecture-04-running-the-tests-you-need.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| -k matches part of the test's name | `exit code 5` | `flags += ["-k", "expiry"]` | `flags += ["-k", "expired"]` |
| A test's id is the file, two colons, and its name | `ERROR: file or directory not found: practice/day-13/04-running-the-tests-you-need/node_bug` | `test = __file__ + ":test_expired_token"` | `test = __file__ + "::test_expired_token"` |

## [Day 14, Lecture 1: An API that explains itself](day-14-lecture-01-an-api-that-explains-itself.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| A tag needs the key name, in lowercase | `    For further information visit https://errors.pydantic.dev/2.14/v/missing` | `{"Name": "items", "description": "For sale."},` | `{"name": "items", "description": "For sale."},` |
| Examples is a list, under the key examples | `KeyError: 'examples'` | `"example": {"name": "Pen"}` | `"examples": [{"name": "Pen"}]` |

## [Day 14, Lecture 2: Docs that tell the truth, and tests that keep them honest](day-14-lecture-02-docs-that-tell-the-truth.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| <= tests 'is a subset': every used tag is documented | `exit code 1` | `assert used == documented` | `assert used <= documented` |
| App.openapi must be the function, not its result | `TypeError: 'dict' object is not callable` | `app.openapi = custom_openapi()` | `app.openapi = custom_openapi` |

## [Day 14, Lecture 3: A README that a stranger can follow](day-14-lecture-03-a-readme-a-stranger-can-follow.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Only lines with an equals sign are settings | `exit code 1` | `pairs = lines` | `pairs = [x for x in lines if "=" in x]` |
| Count the folders between this file and the root | `FileNotFoundError: [Errno 2] No such file or directory: 'practice/day-14/03-a-readme-a-str` | `ROOT = Path(__file__).resolve().parent` | `ROOT = Path(__file__).resolve().parents[3]` |

## [Day 14, Lecture 4: The final check, from a clean clone, and publishing](day-14-lecture-04-the-final-check-and-publishing.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| Set -e, or a failed step still ends in 'passed' | `True` | `script = "ls /no/such/folder 2> /dev/null"` | `script = "set -e; ls /no/such/folder 2> /dev/null"` |
| Trap cleanup EXIT: remove what the script made | `True` |  | `script += "; trap 'rm -rf $WORK' EXIT"` |

## [Day 14, Lecture 5: Why SQLite is not our production database](day-14-lecture-05-why-sqlite-is-not-production.md)

| The mistake | What you see | Wrong | Right |
|---|---|---|---|
| The engine must use the setting, never a hard-coded URL | `sqlite:///./workbase.db` | `engine = create_engine("sqlite:///./workbase.db")` | `engine = create_engine(settings.database_url)` |
| SQLite-only options only for SQLite | `{'check_same_thread': False}` |  | `if not url.startswith("sqlite"):`<br>`return {}` |

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
