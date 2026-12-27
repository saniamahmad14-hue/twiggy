$ErrorActionPreference = 'Stop'
if (-not (Test-Path '.\.venv\Scripts\python.exe')) {
    throw 'Create the local environment first: py -3.12 -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt'
}
& '.\.venv\Scripts\python.exe' -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
