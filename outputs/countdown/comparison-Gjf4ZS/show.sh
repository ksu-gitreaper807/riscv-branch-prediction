#!/bin/bash
set -o pipefail
cd "$(dirname "$0")"
PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 -u ../../../work/live-uart-07W39i/compare_countdown.py "$PWD" 2>&1 | tee console.log
echo "Press Enter to close."
read -r
