# TaskForge
An agent that creates a new coding task for click, checks it, repairs it and scores an AI model on it.

## Setup (needs Python 3.10+, Git and Docker; Linux or macOS)
    git clone --depth 1 --branch 8.4.2 https://github.com/pallets/click click
    docker build -f Dockerfile.sandbox -t taskforge-sandbox .
    export LLM_BASE_URL=...   # any OpenAI-compatible API
    export LLM_API_KEY=...    # never commit this
    export LLM_MODEL=...
    python -m taskforge.server

Open http://127.0.0.1:8000. To host it, set HOST=0.0.0.0 and a RUN_TOKEN.

## Self-test (no API key or Docker needed, uses a scripted model)
    pip install pytest==8.4.2
    TASKFORGE_SANDBOX=local python -m pytest tests

## Base commit
click 8.4.2, b2e30a175449cfda909ee4fbf4a29a6a071cad53
