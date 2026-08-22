#!/bin/bash
cd /home/kira/pentest-lab
fuser -k 8888/tcp 2>/dev/null
sleep 1
python3 vuln_app.py > /tmp/vulnlab.log 2>&1 &
disown
echo "Server started, PID=$!"
