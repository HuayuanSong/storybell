#!/bin/zsh
# Start the local Mac app from Finder after installing the dependencies once.
set -eu
cd "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
    echo "Install the local environment first using the instructions in README.md."
    exit 1
fi

export PORT=7877
url="http://127.0.0.1:$PORT"
storybell_running() {
    curl --silent --fail --max-time 2 "$url/config" |
        .venv/bin/python -c 'import json,sys; sys.exit(json.load(sys.stdin).get("title") != "Storybell")' 2>/dev/null
}

if storybell_running; then
    open "$url"
    exit 0
fi

export GRADIO_ANALYTICS_ENABLED=False
export PYTORCH_ENABLE_MPS_FALLBACK=1
export PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.88
export PYTORCH_MPS_LOW_WATERMARK_RATIO=0.75
(
    for n in {1..45}; do
        sleep 1
        if storybell_running; then
            open "$url"
            break
        fi
    done
) &
echo "Keep this Terminal open while using Storybell. Press Control-C to stop."
exec .venv/bin/python app.py
