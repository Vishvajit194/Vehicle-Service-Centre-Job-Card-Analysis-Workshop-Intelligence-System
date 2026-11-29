#!/bin/sh
set -e
echo "=== Environment Check ==="
echo "PORT: ${PORT}"
echo "Current directory: $(pwd)"
echo "Files in directory:"
ls -la
echo "Database directory:"
ls -la database/ || echo "Database directory not found"
echo "Python version:"
python --version
echo "=== Starting Streamlit ==="
exec streamlit run app.py --server.port=${PORT} --server.address=0.0.0.0 --server.headless=true
