#!/bin/bash
#

set -ex

PORT=${PORT:-7001}

if ! test -d venv
then
    python3 -m venv venv
    ./venv/bin/pip install -r requirements.txt
fi
source venv/bin/activate
# Start the server
gunicorn app:app -k uvicorn.workers.UvicornWorker -w 1 -b 0.0.0.0:$PORT