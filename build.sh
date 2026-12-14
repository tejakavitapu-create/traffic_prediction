
#!/usr/bin/env bash

# Stop the deployment if any command fails
set -o errexit

# Check Python version
python3 --version

# Move into the Django project folder
cd code

# Install Python dependencies
pip install -r requirements.txt

# Run database migrations
python3 manage.py migrate

# Collect static files
python3 manage.py collectstatic --no-input

echo "Build completed successfully!"
