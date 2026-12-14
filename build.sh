#!/usr/bin/env bash
set -o errexit

cd code

python3 --version
pip install -r requirements.txt

python3 manage.py migrate
python3 manage.py collectstatic --no-input
