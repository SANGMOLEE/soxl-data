#!/bin/bash
# 사용: bash run.sh p1_old_rules.py
cd "$(dirname "$0")"; PYTHONWARNINGS=ignore python3 "$@"
