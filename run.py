#!/usr/bin/env python
import os
import subprocess
import sys

# Get PORT from environment, default to 8080 if not set
port = os.environ.get('PORT', '8080')

print(f"Starting Streamlit on port {port}")

# Run streamlit with the correct port
cmd = [
    'streamlit', 'run', 'app.py',
    '--server.port', port,
    '--server.address', '0.0.0.0',
    '--server.headless', 'true'
]

subprocess.run(cmd)
