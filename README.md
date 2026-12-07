# Beep Engineering — Backend Task

A fresher-focused job feed with a JSON HTTP API.

## Setup

```bash
python -m pip install -r requirements.txt
pytest -q
```

## Run

```bash
uvicorn app:app --reload
```

Example: `GET /jobs?city=Pune&q=analyst`.

The endpoint returns JSON sorted newest first and defaults to fresher-friendly roles. Set `fresher_only=false` to include all roles. Interactive API docs are at `/docs`.

The original 325-post dataset is stored as gzip-compressed Base64 text in `data/jobs.json.gz.b64` to keep the GitHub upload text-safe; the loader decodes it transparently.