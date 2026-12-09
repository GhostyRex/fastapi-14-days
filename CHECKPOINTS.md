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
