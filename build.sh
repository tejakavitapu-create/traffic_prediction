
#!/usr/bin/env bash
set -o errexit

python3 --version

pip install -r code/requirements.txt

python3 code/manage.py makemigrations
python3 code/manage.py migrate

python3 code/manage.py collectstatic --no-input
