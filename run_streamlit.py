"""
Helper script to run Streamlit with proper configuration.
This bypasses the initial email prompt by ensuring credentials are set.
"""
import os
import sys
from pathlib import Path

# Set environment variables to avoid prompts
os.environ['STREAMLIT_BROWSER_GATHER_USAGE_STATS'] = 'false'
os.environ['STREAMLIT_SERVER_HEADLESS'] = 'true'

# Ensure Streamlit config directory exists
streamlit_dir = Path.home() / '.streamlit'
streamlit_dir.mkdir(exist_ok=True)

# Create credentials file to skip email prompt
credentials_file = streamlit_dir / 'credentials.toml'
if not credentials_file.exists():
    credentials_file.write_text('[general]\nemail = ""\n', encoding='utf-8')

# Create config file
config_file = streamlit_dir / 'config.toml'
config_content = """[server]
headless = true

[browser]
gatherUsageStats = false
"""
config_file.write_text(config_content, encoding='utf-8')

print("=" * 60)
print("🔧 Workshop Intelligence System")
print("=" * 60)
print("\n✅ Configuration files created successfully")
print(f"✅ Credentials: {credentials_file}")
print(f"✅ Config: {config_file}")
print("\nStarting Streamlit server...")
print("=" * 60)

# Now run streamlit
import subprocess
result = subprocess.run([
    sys.executable, '-m', 'streamlit', 'run', 'app.py',
    '--server.port', '8503',
    '--server.headless', 'true',
    '--browser.gatherUsageStats', 'false'
])

sys.exit(result.returncode)
