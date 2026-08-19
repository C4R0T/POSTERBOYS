#!/bin/bash
cd "$(dirname "$0")"
echo "Installing Flask if needed..."
python3 -m pip install flask --quiet
echo ""
echo "  Site  : http://127.0.0.1:5000"
echo "  Admin : http://127.0.0.1:5000/admin   (password: POSTERBOYX)"
echo ""
echo "Leave this window OPEN. Press Ctrl+C to stop."
( sleep 2; open http://127.0.0.1:5000 ) &
python3 app.py
