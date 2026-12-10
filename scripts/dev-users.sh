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
