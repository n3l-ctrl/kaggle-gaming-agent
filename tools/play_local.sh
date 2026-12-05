#!/usr/bin/env bash
# Play one sample game locally with an agent file (no score is reported locally).
#   GGA_DATA=/path/to/competition/data tools/play_local.sh off_line stack/scripted_agent.py 1
set -euo pipefail
GAME=${1:-off_line}; AGENT=$(realpath "${2:-stack/scripted_agent.py}"); MINUTES=${3:-1}
: "${GGA_DATA:?set GGA_DATA to the unzipped competition data (the folder holding gga/)}"
cd "$GGA_DATA"
GGA_HEADLESS=1 PYTHONPATH="$GGA_DATA" python -m gga.game --game "$GAME" --agent "$AGENT" --minutes "$MINUTES"
