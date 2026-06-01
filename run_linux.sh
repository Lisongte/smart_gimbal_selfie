#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

export SERVO_MODE="${SERVO_MODE:-mock}"
python3 main.py
