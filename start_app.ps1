# Start Streamlit application with automatic configuration
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = "false"
$env:STREAMLIT_SERVER_HEADLESS = "true"

# Ensure credentials file exists to skip email prompt
$credPath = "$env:USERPROFILE\.streamlit\credentials.toml"
if (-not (Test-Path $credPath)) {
    New-Item -ItemType Directory -Path "$env:USERPROFILE\.streamlit" -Force | Out-Null
    @"
[general]
email = ""
"@ | Set-Content -Path $credPath -Encoding UTF8
}

# Start Streamlit
Write-Host "Starting Workshop Intelligence System..."
Write-Host "The application will be available at: http://localhost:8502"
Write-Host "Press Ctrl+C to stop the server"
Write-Host ""

streamlit run app.py --server.port 8502 --server.headless true --browser.gatherUsageStats false
