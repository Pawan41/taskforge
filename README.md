# TaskForge
An agent that creates a new coding task for click, checks it, repairs it and scores an AI model on it.

## Setup (needs Python 3.10+, Git and Docker)
Run these one line at a time. Docker Desktop must be running.

    git clone --depth 1 --branch 8.4.2 https://github.com/pallets/click click
    docker build -f Dockerfile.sandbox -t taskforge-sandbox .
    python3 -m venv .venv
    source .venv/bin/activate
    pip install pytest==8.4.2 certifi

## Start the server
Run these in every new terminal window. The settings are lost when the window closes.

    source .venv/bin/activate
    export LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
    export LLM_MODEL=gemini-3.8-flash
    export SSL_CERT_FILE=$(python -m certifi)
    read -s LLM_API_KEY      # paste your key and press Enter; nothing is shown
    export LLM_API_KEY
    python -m taskforge.server

Open http://127.0.0.1:8000. Any OpenAI-compatible API can be used instead of Gemini.
Never put your API key in a file or commit it. To host it, set HOST=0.0.0.0 and a RUN_TOKEN.

## Use it
1. Click **Start a run** and leave the access code empty when running locally.
2. Watch the agent create a task, test it and repair it if a check fails.
3. Read the score at the bottom. 1 means the model passed all the new tests.
4. Press Ctrl + C in the terminal to stop the server.

Sample runs produced by the agent are in `samples/`. **View a saved run** shows the newest one without calling the AI service.
If the service is busy, TaskForge retries automatically; if a run still fails, wait a few minutes.

## Troubleshooting
| Error | Cause and fix |
|---|---|
| `'LLM_BASE_URL'` (or another `LLM_` name) | Settings are missing. Stop the server and run "Start the server" again. |
| `CERTIFICATE_VERIFY_FAILED` | Run `export SSL_CERT_FILE=$(python -m certifi)`, then restart the server. |
| `failed to connect to the docker API` | Docker is not running. Open Docker Desktop. |

## Self-test (no API key needed, uses a scripted model)
    python -m pytest tests

## Base commit
click 8.4.2, b2e30a175449cfda909ee4fbf4a29a6a071cad53

## Sharing a public link
Set an access code before starting the server, then start a tunnel:

    export RUN_TOKEN=your-secret-code
    python -m taskforge.server
    cloudflared tunnel --url http://127.0.0.1:8000

## First, get the code
    git clone https://github.com/Pawan41/taskforge.git
    cd taskforge
