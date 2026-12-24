# Cheatsheets

One cheatsheet per lecture: the key ideas, the commands, the examples with their real output, what the lecture adds to Workbase, the Validate step, the bug fixes, the exercise and the recap. Watch the lecture first, then keep its cheatsheet open while you practise.

- [All bug fixes in the course](bug-fixes.md)

| Lecture | In one line |
|---|---|
| [Module 00, Lecture 01: Course overview](module-00-lecture-01-course-overview.md) | What you build, what you need, and how every day works. |
| [Module 00, Lecture 02: Prepare your computer](module-00-lecture-02-prepare-your-computer.md) | Prepare Ubuntu 26.04 with Git, Python 3.14, the venv package and curl, and always work in your Linux home folder. |
| [Module 00, Lecture 03: Get the starter and learn the daily routine](module-00-lecture-03-get-the-starter.md) | Bring the starter into your course folder with four git commands, run the one setup command, and learn the daily routine and the catch-up command. |
| [Day 1, Lecture 1: The virtual environment and the packages](day-01-lecture-01-virtual-environment-and-packages.md) | A virtual environment is one project's own Python and packages; `requirements.txt` pins their exact versions. |
| [Day 1, Lecture 2: Project structure and your first app](day-01-lecture-02-project-structure-and-first-app.md) | Lay out the project's packages and write the first app: one `FastAPI` object and one route. |
| [Day 1, Lecture 3: Running the server and the automatic docs](day-01-lecture-03-running-the-server-and-the-docs.md) | Uvicorn runs the app as a server; `/docs` and `/redoc` draw the OpenAPI schema FastAPI builds from your code. |
| [Day 1, Lecture 4: Configuration with settings](day-01-lecture-04-configuration-with-settings.md) | Settings come from the code's defaults, a `.env` file and environment variables; the app no longer hard-codes its name. |
| [Day 2, Lecture 1: Routers and your first list endpoint](day-02-lecture-01-routers-and-the-first-list.md) | Give each area of the API its own router, and answer `GET /projects` from an in-memory store. |
| [Day 2, Lecture 2: Path parameters and 404 errors](day-02-lecture-02-path-parameters-and-404.md) | Read the id from the path, convert it to an `int`, and answer 404 when there is no such project. |
| [Day 2, Lecture 3: Request bodies and creating projects](day-02-lecture-03-request-bodies-and-creating.md) | Accept a JSON body checked by a pydantic model, and create projects with `POST /projects`, answering 201. |
| [Day 2, Lecture 4: Replacing and deleting, and removing repetition](day-02-lecture-04-replacing-deleting-and-repetition.md) | Replace a project with `PUT`, delete it with `DELETE` and 204, and move the repeated lookup into one helper. |
| [Day 2, Lecture 5: Query parameters](day-02-lecture-05-query-parameters.md) | A parameter that isn't in the path comes from the query string: `GET /projects?limit=2`. |
| [Day 3, Lecture 1: Separate schemas for create, update and read](day-03-lecture-01-schemas-for-create-update-read.md) | Use one schema per job: `ProjectCreate`, `ProjectUpdate` and `ProjectRead`, and a `PATCH` that changes only the fields sent. |
| [Day 3, Lecture 2: Field constraints, enums and query limits](day-03-lecture-02-constraints-enums-and-limits.md) | Declare the rules on the fields: lengths and ranges with `Field`, fixed choices with a `StrEnum`, query limits with `Query`. |
| [Day 3, Lecture 3: Response models and hiding internal data](day-03-lecture-03-response-models.md) | `response_model` decides what the client receives, so internal fields can't leak. |
| [Day 3, Lecture 4: Your first tests with pytest](day-03-lecture-04-first-tests-with-pytest.md) | Write the first tests: functions named `test_...` with `assert`, a `TestClient` that calls the app without a server, and a fixture that resets the store. |
| [Day 4, Lecture 1: The database connection](day-04-lecture-01-the-database-connection.md) | Connect to SQLite with SQLAlchemy: an engine from a URL, a session factory, and a `get_db` that always closes its session. |
| [Day 4, Lecture 2: The Project model](day-04-lecture-02-the-project-model.md) | Describe the projects table as a SQLAlchemy model: a class whose attributes are columns. |
| [Day 4, Lecture 3: Migrations with Alembic](day-04-lecture-03-migrations-with-alembic.md) | Create the real table with an Alembic migration, the history of every change to the database. |
| [Day 4, Lecture 4: Using the database in your endpoints](day-04-lecture-04-database-in-the-endpoints.md) | Replace the in-memory store with the database: every route gets its own session through `Depends`. |
| [Day 4, Lecture 5: Tests on a temporary database](day-04-lecture-05-tests-on-a-temporary-database.md) | Run the tests on an in-memory database, so they never touch `workbase.db`. |
| [Day 5, Lecture 1: Foreign keys and naming conventions for SQLite](day-05-lecture-01-foreign-keys-and-naming.md) | Prepare SQLite for related tables: switch foreign keys on for every connection, and name every constraint. |
| [Day 5, Lecture 2: The models and their relationships](day-05-lecture-02-models-and-relationships.md) | Add the users, workspaces, members and tasks models, linked by foreign keys and relationships. |
| [Day 5, Lecture 3: The migration](day-05-lecture-03-the-migration.md) | Write one migration for the new tables, and read Alembic's history. |
| [Day 5, Lecture 4: Tasks in the API, and relationships in responses](day-05-lecture-04-tasks-and-nested-responses.md) | Create and list tasks inside a project, and return a project with its tasks nested in the answer. |
| [Day 5, Lecture 5: Foreign keys, cascades and tests](day-05-lecture-05-foreign-keys-cascades-and-tests.md) | Test the database rules themselves: foreign keys that refuse bad links, and cascades that delete children. |
| [Day 6, Lecture 1: Dependencies that fetch a record or return 404](day-06-lecture-01-dependencies-that-fetch-or-404.md) | Move "find the project or answer 404" into a dependency, so every route gets a real project. |
| [Day 6, Lecture 2: A router for tasks](day-06-lecture-02-a-router-for-tasks.md) | Give tasks their own router, without a prefix, because their paths start differently. |
| [Day 6, Lecture 3: Read, update and delete a task](day-06-lecture-03-read-update-delete-a-task.md) | Read, change and delete one task, and keep required fields from being erased. |
| [Day 6, Lecture 4: Validating relationships, and a bug from Day 3](day-06-lecture-04-validating-relationships-and-a-bug.md) | Check that an assignee exists before saving, and fix a Day 3 bug with `model_fields_set`. |
| [Day 6, Lecture 5: Tests for the Tasks API](day-06-lecture-05-tests-for-the-tasks-api.md) | Test the tasks API, with one test that runs over several inputs. |
| [Day 7, Lecture 1: Why we hash passwords, and how](day-07-lecture-01-why-we-hash-passwords.md) | Store passwords only as slow, salted hashes, made and checked with pwdlib's Argon2. |
| [Day 7, Lecture 2: Registration schemas](day-07-lecture-02-registration-schemas.md) | Describe registration with `UserCreate` and `UserRead`, and store emails in lower case. |
| [Day 7, Lecture 3: The register endpoint and duplicate emails](day-07-lecture-03-the-register-endpoint.md) | `POST /auth/register` creates a user with a hashed password, and answers 409 for an email already taken. |
| [Day 7, Lecture 4: Tests for registration](day-07-lecture-04-tests-for-registration.md) | Test registration, including that the password never appears anywhere it shouldn't. |
| [Day 8, Lecture 1: How tokens work, and a secret key](day-08-lecture-01-how-tokens-work.md) | A JWT carries the user's id, signed with a secret key; Workbase refuses to start without a real key. |
| [Day 8, Lecture 2: Creating and reading tokens](day-08-lecture-02-creating-and-reading-tokens.md) | Create a token with an expiry, and read it back safely, getting `None` for any bad token. |
| [Day 8, Lecture 3: The login endpoint](day-08-lecture-03-the-login-endpoint.md) | `POST /auth/login` checks the email and password from a form and returns an access token. |
| [Day 8, Lecture 4: Protecting the API with get_current_user](day-08-lecture-04-protecting-the-api.md) | Require a valid token everywhere except registration, login and health, with one `get_current_user` dependency. |
| [Day 8, Lecture 5: Tests with a logged-in user](day-08-lecture-05-tests-with-a-logged-in-user.md) | Give the tests a logged-in client, built on the anonymous one. |
| [Day 9, Lecture 1: Workspaces, and a dependency that checks membership](day-09-lecture-01-workspaces-and-membership.md) | Add workspaces and a dependency that lets only members in, answering 404 to everyone else. |
| [Day 9, Lecture 2: Members, roles and the last owner](day-09-lecture-02-members-roles-and-the-last-owner.md) | Let owners add and remove members, and never remove the last owner. |
| [Day 9, Lecture 3: A workspace on every project: the migration](day-09-lecture-03-a-workspace-on-every-project.md) | Give every project a `workspace_id`, with a migration that handles the projects that already exist. |
| [Day 9, Lecture 4: Scoping projects and tasks to a workspace](day-09-lecture-04-scoping-projects-and-tasks.md) | Scope every project and task lookup to the user's workspaces, so outsiders find nothing. |
| [Day 9, Lecture 5: Tests for who may do what](day-09-lecture-05-tests-for-who-may-do-what.md) | Test the permissions for each role, with a factory fixture that makes as many logged-in users as a test needs. |
| [Day 10, Lecture 1: The comments table](day-10-lecture-01-the-comments-table.md) | Add comments on tasks: a model with a timestamp the database fills in, and a migration. |
| [Day 10, Lecture 2: Comment endpoints, and never trusting the request body](day-10-lecture-02-comment-endpoints.md) | Post and list comments, taking the author from the token and never from the request body. |
| [Day 10, Lecture 3: One error format everywhere](day-10-lecture-03-one-error-format.md) | Give every error the same shape: `{"error": {"code": ..., "message": ..., "details": ...}}`. |
| [Day 10, Lecture 4: Errors nobody planned for](day-10-lecture-04-errors-nobody-planned-for.md) | Answer crashes with a 500 in the same shape, without details, and log the full error for yourself. |
| [Day 10, Lecture 5: Tests for comments](day-10-lecture-05-tests-for-comments.md) | Test comments: who may post and read them, their order, and the author. |
| [Day 11, Lecture 1: Pagination](day-11-lecture-01-pagination.md) | Return task lists in pages: an envelope with `items`, `total`, `limit` and `offset`. |
| [Day 11, Lecture 2: Filtering and searching](day-11-lecture-02-filtering-and-searching.md) | Filter tasks by status, priority and assignee, and search their titles. |
| [Day 11, Lecture 3: Sorting](day-11-lecture-03-sorting.md) | Sort tasks by an allowed field, ascending or descending, with undated tasks last. |
| [Day 11, Lecture 4: Tests for lists](day-11-lecture-04-tests-for-lists.md) | Test pages, filters and sorts against a known dataset with exact expected lists. |
| [Day 12, Lecture 1: Work that can wait, and the activity table](day-12-lecture-01-work-that-can-wait.md) | Run work after the response with `BackgroundTasks`, and add the activity table it will fill. |
| [Day 12, Lecture 2: Recording activity in the background](day-12-lecture-02-recording-activity.md) | Record task events in a workspace's activity feed, in the background, through a factory tests can swap. |
| [Day 12, Lecture 3: Logging](day-12-lecture-03-logging.md) | Configure logging once, and log every request in one middleware. |
| [Day 12, Lecture 4: CORS](day-12-lecture-04-cors.md) | Let a browser front end on another origin call the API, and nobody else. |
| [Day 12, Lecture 5: Tests for background work, logs and CORS](day-12-lecture-05-tests-for-background-logs-and-cors.md) | Test background writes, log lines and CORS answers. |
| [Day 13, Lecture 1: Measure first, then speed up](day-13-lecture-01-measure-then-speed-up.md) | Measure the slow tests first, then make password hashing cheap in tests only. |
| [Day 13, Lecture 2: Reading a coverage report](day-13-lecture-02-reading-coverage.md) | Read a coverage report: which lines ran, and which never did. |
| [Day 13, Lecture 3: Closing the gaps, feature by feature](day-13-lecture-03-closing-the-gaps.md) | Close the coverage gaps with tests for tokens, settings, roles, assignees, activity failures and the database helpers. |
| [Day 13, Lecture 4: Running the tests you need](day-13-lecture-04-running-the-tests-you-need.md) | Run only the tests you need: one file, one test, the names that match, or stop at the first failure. |
| [Day 14, Lecture 1: An API that explains itself](day-14-lecture-01-an-api-that-explains-itself.md) | Make `/docs` explain the API: a description, a sentence per tag, summaries on endpoints and examples on schemas. |
| [Day 14, Lecture 2: Docs that tell the truth, and tests that keep them honest](day-14-lecture-02-docs-that-tell-the-truth.md) | Make the docs show the real error format, and test that the docs stay complete. |
| [Day 14, Lecture 3: A README that a stranger can follow](day-14-lecture-03-a-readme-a-stranger-can-follow.md) | Write a README that answers what it is, how to run it, how to use it and how it works, and test that it stays complete. |
| [Day 14, Lecture 4: The final check, from a clean clone, and publishing](day-14-lecture-04-the-final-check-and-publishing.md) | Prove the project works from a clean clone, following only the README, then publish it on your own GitHub. |
| [Day 14, Lecture 5: Why SQLite is not our production database](day-14-lecture-05-why-sqlite-is-not-production.md) | Know where SQLite stops being enough, and why the next course moves Workbase to PostgreSQL. |

## Practise more

- More bug fixes: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
- More practice: [GrowTechSkill Skill Gym](https://growtechskill.com/skill-gym/)
