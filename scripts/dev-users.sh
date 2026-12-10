# Usage: source scripts/dev-users.sh
# Registers ana, bob and carol (if they do not exist yet), logs them in, and sets $ANA, $BOB and $CAROL.
# On an empty database they get ids 1, 2 and 3.
BASE=${BASE:-http://127.0.0.1:8000}

for who in ana bob carol; do
  curl -s -o /dev/null -X POST "$BASE/auth/register" -H "Content-Type: application/json" \
    -d "{\"email\": \"$who@example.com\", \"full_name\": \"$who\", \"password\": \"s3cret-pass\"}"
done

login() {
  curl -s -X POST "$BASE/auth/login" -d "username=$1@example.com&password=s3cret-pass" \
    | python -c 'import sys, json; print(json.load(sys.stdin)["access_token"])'
}
ANA=$(login ana)
BOB=$(login bob)
CAROL=$(login carol)

# Usage: call <token> <METHOD> <path> [json-body]
# Prints the response body, then the HTTP status code on its own line.
call() {
  local token=$1 method=$2 path=$3 body=${4:-}
  if [ -n "$body" ]; then
    curl -s -w "\n%{http_code}\n" -X "$method" "$BASE$path" \
      -H "Authorization: Bearer $token" -H "Content-Type: application/json" -d "$body"
  else
    curl -s -w "\n%{http_code}\n" -X "$method" "$BASE$path" -H "Authorization: Bearer $token"
  fi
}

# Usage: page_summary <token> <path>
# Prints "total=<n> titles=<title,title,...>" for a page of tasks.
page_summary() {
  curl -s "$BASE$2" -H "Authorization: Bearer $1" | python -c 'import sys, json; d = json.load(sys.stdin); print("total=%s titles=%s" % (d["total"], ",".join(t["title"] for t in d["items"])))'
}

# Usage: activity_summary <token> <path>
# Prints "total=<n> actions=<action:detail,...>" for a page of activity.
activity_summary() {
  curl -s "$BASE$2" -H "Authorization: Bearer $1" | python -c 'import sys, json; d = json.load(sys.stdin); print("total=%s actions=%s" % (d["total"], ",".join("%s:%s" % (a["action"], a["detail"]) for a in d["items"])))'
}

# Usage: seed_tasks   (on an empty database)
# Creates workspace 1 (Ana owner, Bob member), project 1 and four tasks. Task 3 is assigned to Bob.
seed_tasks() {
  call $ANA POST /workspaces '{"name": "Acme"}' > /dev/null
  call $ANA POST /workspaces/1/members '{"email": "bob@example.com"}' > /dev/null
  call $ANA POST /workspaces/1/projects '{"name": "Alpha"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Write spec", "priority": "high", "due_date": "2030-03-01"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Fix login bug", "due_date": "2030-01-01"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Deploy", "status": "done", "priority": "high"}' > /dev/null
  call $ANA POST /projects/1/tasks '{"title": "Review login page", "priority": "low", "due_date": "2030-02-01"}' > /dev/null
  call $ANA PATCH /tasks/3 '{"assignee_id": 2}' > /dev/null
}
