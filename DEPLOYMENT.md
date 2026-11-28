# Deployment Guide

This comprehensive guide covers deploying the Workshop Intelligence System in multiple environments: local development (Windows, macOS, Linux), cloud deployment (Streamlit Cloud), and production server configurations.

## Table of Contents

1. [Local Deployment](#local-deployment)
   - [Windows](#windows)
   - [macOS](#macos)
   - [Linux](#linux)
2. [Environment Variables Reference](#environment-variables-reference)
3. [Streamlit Cloud Deployment](#streamlit-cloud-deployment)
4. [Database File Placement](#database-file-placement)
5. [Port Configuration](#port-configuration)
6. [Security Considerations](#security-considerations)
7. [Requirements and Dependencies](#requirements-and-dependencies)
8. [Troubleshooting Deployment Issues](#troubleshooting-deployment-issues)

---

## Local Deployment

### Prerequisites

Before starting, ensure you have:
- **Python 3.12 or higher** installed
- **pip** package manager (comes with Python)
- **Git** (optional, for cloning repository)
- **Command-line access** (PowerShell, Terminal, or Bash)

Verify installations:
```bash
python --version  # Should show Python 3.12.x or higher
pip --version     # Should show pip version
```

---

### Windows

#### Step 1: Download or Clone the Project

**Option A: Clone with Git**
```powershell
git clone <repository-url>
cd "Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System"
```

**Option B: Download ZIP**
1. Download the project ZIP file
2. Extract to a folder (e.g., `C:\Projects\workshop-intelligence`)
3. Open PowerShell and navigate to the folder:
   ```powershell
   cd "C:\Projects\workshop-intelligence"
   ```

#### Step 2: Create Virtual Environment

```powershell
python -m venv .venv
```

This creates a `.venv` folder containing an isolated Python environment.

#### Step 3: Activate Virtual Environment

```powershell
.venv\Scripts\activate
```

Your prompt should change to show `(.venv)` prefix:
```
(.venv) PS C:\Projects\workshop-intelligence>
```

#### Step 4: Install Dependencies

```powershell
pip install -r requirements.txt
```

This installs all required packages (Streamlit, Pandas, Plotly, etc.). Installation takes 2-5 minutes depending on your internet connection.

**Expected output**:
```
Installing collected packages: streamlit, sqlalchemy, pandas, plotly...
Successfully installed streamlit-1.31.0 pandas-2.2.0 ...
```

#### Step 5: Place Database File

Ensure `vehicle_service_centre_analytics.db` is in the project root:
```
Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System/
├── vehicle_service_centre_analytics.db  ← Database file here
├── app.py
├── config.py
└── ...
```

If the database is elsewhere, note its path for Step 6.

#### Step 6: Configure Environment Variables

```powershell
copy .env.example .env
notepad .env
```

Edit the `.env` file (see [Environment Variables Reference](#environment-variables-reference) below).

**Minimum required**: Verify `DATABASE_PATH` points to your database file.

#### Step 7: Validate Configuration

```powershell
python config.py
```

**Expected output**:
```
✅ Configuration is valid
Database: C:\Projects\workshop-intelligence\vehicle_service_centre_analytics.db
Operating hours: 8h/day, 5 days/week
Confidence thresholds: High=90, Medium=70
Matching weights: {'vehicle_match': 40, 'date_proximity': 25, ...}
```

If you see errors, review your `.env` file and database path.

#### Step 8: Run the Application

```powershell
streamlit run app.py
```

**Expected output**:
```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.1.100:8501
```

#### Step 9: Access the Application

Open your web browser and navigate to: **http://localhost:8501**

The dashboard should load with 9 KPI cards and interactive charts.

#### Stopping the Application

Press `Ctrl + C` in PowerShell to stop the Streamlit server.

#### Deactivating Virtual Environment

```powershell
deactivate
```

---

### macOS

#### Step 1: Download or Clone the Project

**Option A: Clone with Git**
```bash
git clone <repository-url>
cd "Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System"
```

**Option B: Download ZIP**
1. Download and extract the ZIP file
2. Open Terminal and navigate to the folder:
   ```bash
   cd ~/Downloads/workshop-intelligence
   ```

#### Step 2: Create Virtual Environment

```bash
python3 -m venv .venv
```

**Note**: Use `python3` on macOS/Linux to ensure Python 3.x is used.

#### Step 3: Activate Virtual Environment

```bash
source .venv/bin/activate
```

Your prompt should change to show `(.venv)` prefix:
```
(.venv) username@MacBook workshop-intelligence %
```

#### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

Installation takes 2-5 minutes. If you encounter permission errors, ensure you're in the activated virtual environment (not using `sudo`).

#### Step 5: Place Database File

```bash
# Verify database file is present
ls -lh vehicle_service_centre_analytics.db

# If not present, copy from another location
cp /path/to/vehicle_service_centre_analytics.db .
```

#### Step 6: Configure Environment Variables

```bash
cp .env.example .env
nano .env  # or use vim, TextEdit, etc.
```

Edit the `.env` file as needed. Press `Ctrl + O` to save, `Ctrl + X` to exit (nano).

#### Step 7: Validate Configuration

```bash
python config.py
```

Verify no errors are reported.

#### Step 8: Run the Application

```bash
streamlit run app.py
```

The terminal will display the local URL: **http://localhost:8501**

#### Step 9: Access the Application

Open Safari, Chrome, or Firefox and navigate to: **http://localhost:8501**

#### Stopping the Application

Press `Ctrl + C` in Terminal.

#### Deactivating Virtual Environment

```bash
deactivate
```

---

### Linux

#### Step 1: Download or Clone the Project

```bash
git clone <repository-url>
cd "Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System"
```

Or download and extract the ZIP file, then navigate to the folder.

#### Step 2: Create Virtual Environment

```bash
python3 -m venv .venv
```

If `python3-venv` is not installed:
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3-venv

# Fedora/RHEL
sudo dnf install python3-virtualenv

# Arch
sudo pacman -S python-virtualenv
```

#### Step 3: Activate Virtual Environment

```bash
source .venv/bin/activate
```

#### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

#### Step 5: Place Database File

```bash
ls -lh vehicle_service_centre_analytics.db
```

If not present, copy from the appropriate location.

#### Step 6: Configure Environment Variables

```bash
cp .env.example .env
vi .env  # or nano, gedit, etc.
```

#### Step 7: Validate Configuration

```bash
python config.py
```

#### Step 8: Run the Application

```bash
streamlit run app.py
```

#### Step 9: Access the Application

Navigate to **http://localhost:8501** in your browser.

#### Running as a Background Service (Optional)

For long-running deployments, use `screen` or `tmux`:

**Using screen**:
```bash
screen -S workshop-app
streamlit run app.py --server.headless true
# Press Ctrl+A, then D to detach
# To reattach: screen -r workshop-app
```

**Using systemd** (for production):

Create `/etc/systemd/system/workshop-intelligence.service`:
```ini
[Unit]
Description=Workshop Intelligence System
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/path/to/workshop-intelligence
Environment="PATH=/path/to/workshop-intelligence/.venv/bin"
ExecStart=/path/to/workshop-intelligence/.venv/bin/streamlit run app.py --server.headless true --server.port 8501
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable workshop-intelligence
sudo systemctl start workshop-intelligence
sudo systemctl status workshop-intelligence
```

---

## Environment Variables Reference

All configuration is managed via environment variables in the `.env` file. Copy `.env.example` to `.env` and customize as needed.

### Complete Variable Reference

| Variable | Default | Type | Description |
|----------|---------|------|-------------|
| `DATABASE_PATH` | `vehicle_service_centre_analytics.db` | String | Path to SQLite database file (relative to project root or absolute path) |
| `APP_TITLE` | `Workshop Intelligence System` | String | Browser tab title and page header |
| `APP_ICON` | `🔧` | Emoji | Browser tab icon (emoji or path to .ico file) |
| `OPERATING_HOURS_PER_DAY` | `8` | Integer | Workshop operating hours per day (1-24) |
| `OPERATING_DAYS_PER_WEEK` | `5` | Integer | Workshop operating days per week (1-7) |
| `CONFIDENCE_THRESHOLD_HIGH` | `90` | Integer | Minimum score for High confidence parts matches (0-100) |
| `CONFIDENCE_THRESHOLD_MEDIUM` | `70` | Integer | Minimum score for Medium confidence parts matches (0-100) |
| `REPEAT_REPAIR_WINDOW_DAYS` | `30` | Integer | Maximum days between repairs to flag as potential repeat (must be positive) |
| `DEBUG` | `False` | Boolean | Enable debug mode (shows detailed error tracebacks in UI) |

### Variable Details

#### DATABASE_PATH

**Purpose**: Specifies the location of the SQLite database file.

**Formats**:
- **Relative path** (default): `vehicle_service_centre_analytics.db`
  - Looks in project root directory
- **Absolute path** (Windows): `C:\Data\workshop.db`
- **Absolute path** (macOS/Linux): `/home/user/data/workshop.db`
- **Subdirectory**: `data/workshop.db`

**Validation**: Application checks if file exists on startup and raises `FileNotFoundError` if missing.

**Example**:
```env
DATABASE_PATH=vehicle_service_centre_analytics.db
```

---

#### APP_TITLE

**Purpose**: Sets the browser tab title and can be used in page headers.

**Example**:
```env
APP_TITLE=My Workshop Analytics
```

---

#### APP_ICON

**Purpose**: Browser tab icon (favicon).

**Supported**:
- Emoji: `🔧`, `🚗`, `⚙️`
- Path to .ico file: `assets/favicon.ico` (requires file in project)

**Example**:
```env
APP_ICON=🚗
```

---

#### OPERATING_HOURS_PER_DAY

**Purpose**: Defines workshop operating hours for bay utilization calculations.

**Range**: 1-24  
**Impact**: Used in formula: `Available Hours = (Working Days) × OPERATING_HOURS_PER_DAY`

**Example** (10-hour workday):
```env
OPERATING_HOURS_PER_DAY=10
```

---

#### OPERATING_DAYS_PER_WEEK

**Purpose**: Defines workshop operating days for bay utilization calculations.

**Range**: 1-7  
**Common Values**:
- `5`: Mon-Fri operation
- `6`: Mon-Sat operation
- `7`: 7-day operation

**Impact**: Used in formula: `Working Days = (Calendar Days / 7) × OPERATING_DAYS_PER_WEEK`

**Example** (6-day operation):
```env
OPERATING_DAYS_PER_WEEK=6
```

---

#### CONFIDENCE_THRESHOLD_HIGH

**Purpose**: Minimum match score (0-100) to classify as "High Confidence" in parts matching.

**Default**: 90  
**Recommendation**: Set higher (95) for conservative matching, lower (85) for more candidates.

**Example**:
```env
CONFIDENCE_THRESHOLD_HIGH=95
```

---

#### CONFIDENCE_THRESHOLD_MEDIUM

**Purpose**: Minimum match score (0-100) to classify as "Medium Confidence" in parts matching.

**Default**: 70  
**Constraint**: Must be ≤ `CONFIDENCE_THRESHOLD_HIGH`

**Example**:
```env
CONFIDENCE_THRESHOLD_MEDIUM=75
```

---

#### REPEAT_REPAIR_WINDOW_DAYS

**Purpose**: Maximum days between repairs to consider as potential repeat/comeback.

**Default**: 30  
**Range**: Must be positive integer  
**Use Cases**:
- `14`: Stricter repeat detection (2 weeks)
- `30`: Standard (1 month)
- `60`: Wider window (2 months)

**Example**:
```env
REPEAT_REPAIR_WINDOW_DAYS=60
```

---

#### DEBUG

**Purpose**: Enable detailed error tracebacks in the Streamlit UI.

**Default**: `False`  
**Values**: `True` or `False` (case-insensitive)

**When to enable**:
- Development: Always enable
- Production: Disable (hides internal error details from users)
- Troubleshooting: Temporarily enable to diagnose issues

**Example**:
```env
DEBUG=True
```

---

## Streamlit Cloud Deployment

Streamlit Cloud provides free hosting for Streamlit applications with GitHub integration.

### Prerequisites

- GitHub account
- Project pushed to a GitHub repository
- Streamlit Cloud account (free at https://share.streamlit.io)

### Step 1: Prepare Repository

**Important**: The database file and `.env` are excluded from git by default (`.gitignore`).

#### Option A: Include Database in Repository (Small Files)

The SQLite database (~5-10 MB) is small enough to include in the repository for demo purposes.

**Remove from .gitignore** (if needed):
```bash
# Edit .gitignore and remove or comment out:
# *.db

# Commit the database file
git add vehicle_service_centre_analytics.db
git commit -m "Add database for Streamlit Cloud deployment"
git push origin main
```

#### Option B: Use Streamlit Secrets for Database Path

Upload the database file separately and reference it via secrets (see Step 4).

### Step 2: Push to GitHub

```bash
git add .
git commit -m "Prepare for Streamlit Cloud deployment"
git push origin main
```

Verify all files are present in your GitHub repository **except** `.env` (which should be gitignored).

### Step 3: Create Streamlit Cloud App

1. Go to https://share.streamlit.io
2. Click **"New app"**
3. Connect your GitHub account (if not already connected)
4. Select:
   - **Repository**: Your workshop intelligence repository
   - **Branch**: `main` (or your default branch)
   - **Main file path**: `app.py`
5. Click **"Advanced settings"** (optional, to configure secrets before first deploy)

### Step 4: Configure Secrets

Streamlit Cloud uses a `secrets.toml` format for environment variables.

In the **Advanced settings** or **App settings → Secrets**, add:

```toml
# Database Configuration
DATABASE_PATH = "vehicle_service_centre_analytics.db"

# Application Configuration
APP_TITLE = "Workshop Intelligence System"
APP_ICON = "🔧"

# Bay Utilization Settings
OPERATING_HOURS_PER_DAY = 8
OPERATING_DAYS_PER_WEEK = 5

# Matching Engine Configuration
CONFIDENCE_THRESHOLD_HIGH = 90
CONFIDENCE_THRESHOLD_MEDIUM = 70

# Repeat Repair Detection
REPEAT_REPAIR_WINDOW_DAYS = 30

# Debug Mode
DEBUG = false
```

**Note**: Secrets in Streamlit Cloud are accessed via `st.secrets`, but our application uses `python-dotenv`. To bridge this, you can modify `config.py` to check `st.secrets` as a fallback, or use environment variables.

**Alternative**: Set environment variables in Streamlit Cloud's settings (not all plans support this).

### Step 5: Deploy

Click **"Deploy"**

Streamlit Cloud will:
1. Clone your repository
2. Install dependencies from `requirements.txt`
3. Run `streamlit run app.py`

**Deployment time**: 2-5 minutes

### Step 6: Access Your App

Once deployed, you'll receive a public URL:
```
https://your-username-workshop-intelligence-app-xyz.streamlit.app
```

Share this URL to provide access to the dashboard.

### Step 7: Monitor and Update

**View Logs**: Click "Manage app" → "Logs" to see application output and errors.

**Redeploy**: Push changes to GitHub, and Streamlit Cloud auto-redeploys on every commit to the main branch.

**Stop App**: Click "Manage app" → "⋮" → "Stop app" (to pause or delete).

### Troubleshooting Streamlit Cloud

**Database not found**:
- Ensure `vehicle_service_centre_analytics.db` is in the repository and not gitignored
- Verify `DATABASE_PATH` in secrets matches the actual file name

**Module not found**:
- Verify `requirements.txt` includes all dependencies
- Check the deployment log for `pip install` errors

**Application crashes on startup**:
- Enable `DEBUG=true` in secrets
- Check logs for detailed error messages
- Ensure `config.validate_config()` passes

---

## Database File Placement

The application expects the database file to be accessible at the path specified by `DATABASE_PATH`.

### Default Behavior

**Default `DATABASE_PATH`**: `vehicle_service_centre_analytics.db`

The application looks for the file in the **project root directory**:
```
Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System/
├── vehicle_service_centre_analytics.db  ← Here
├── app.py
└── config.py
```

### Custom Locations

#### Relative Path (Subdirectory)

```env
DATABASE_PATH=data/workshop.db
```

Directory structure:
```
Vehicle Service Centre Job-Card Analysis & Workshop Intelligence System/
├── data/
│   └── workshop.db  ← Database here
├── app.py
└── config.py
```

#### Absolute Path (Windows)

```env
DATABASE_PATH=C:\Data\workshop.db
```

#### Absolute Path (macOS/Linux)

```env
DATABASE_PATH=/var/data/workshop.db
```

### Validation

On startup, the application calls `config.validate_config()` which checks:
```python
if not DATABASE_FULL_PATH.exists():
    raise FileNotFoundError(f"Database file not found at: {DATABASE_FULL_PATH}")
```

If validation fails, the application displays a user-friendly error message with the expected path.

### Database File Security

**Local Development**: Place the database in the project root or a `data/` subdirectory.

**Production**: Consider placing the database outside the web root with an absolute path:
```env
DATABASE_PATH=/opt/workshop-data/analytics.db
```

**Cloud Deployment**: Include the database in the repository (for small files) or use cloud storage with a URL-based path (requires custom implementation).

---

## Port Configuration

By default, Streamlit runs on **port 8501**. Customize the port using command-line arguments.

### Custom Port

```bash
streamlit run app.py --server.port 8080
```

Access at: **http://localhost:8080**

### Common Ports

| Port | Use Case |
|------|----------|
| 8501 | Streamlit default |
| 8080 | Alternative HTTP port (avoid conflicts with other services) |
| 8888 | Jupyter Notebook alternative |
| 80 | HTTP standard (requires admin/root privileges) |
| 443 | HTTPS standard (requires SSL certificate and admin/root) |

### Headless Mode (Server Deployment)

Disable browser auto-launch for server deployments:

```bash
streamlit run app.py --server.headless true
```

### Combined Options

```bash
streamlit run app.py --server.port 8080 --server.headless true
```

### Configuration File (Optional)

Create `.streamlit/config.toml` for persistent configuration:

```toml
[server]
port = 8080
headless = true
enableCORS = false
enableXsrfProtection = true

[browser]
gatherUsageStats = false
```

---

## Security Considerations

### 1. Never Commit Sensitive Data

**Protected by `.gitignore`**:
- `.env` – Contains configuration secrets
- `*.db` – Database files (if containing sensitive data)
- `__pycache__/`, `.pytest_cache/` – Temporary files

**Verify before committing**:
```bash
git status
```

Ensure `.env` and `.db` files are **not** listed as changes to be committed.

### 2. Database File Access

**Risk**: The SQLite database contains all workshop data.

**Mitigation**:
- **Local**: Restrict file permissions: `chmod 600 vehicle_service_centre_analytics.db` (Linux/macOS)
- **Production**: Place database outside the web-accessible directory
- **Cloud**: Use Streamlit Cloud's private repositories and secrets

### 3. Read-Only Application

**Current State**: The application is **read-only** except for the parts matching audit trail (`match_decisions.jsonl`).

**No write operations** to the database:
- Job cards cannot be edited
- Parts cannot be added
- Invoices cannot be modified

**Exception**: Parts matching decisions are appended to `.agents/tasks/match_decisions.jsonl`. This file is append-only and does not modify the database.

### 4. Secrets Management

**Local Development**:
```bash
# Create .env from template
cp .env.example .env

# Restrict permissions (Linux/macOS)
chmod 600 .env
```

**Production/Cloud**:
- Use environment variables (not `.env` files)
- Streamlit Cloud: Use built-in Secrets management
- Docker: Pass via `-e` flags or `docker-compose.yml`

### 5. Network Exposure

**Default**: Streamlit binds to `localhost` (127.0.0.1) only.

**To expose to network**:
```bash
streamlit run app.py --server.address 0.0.0.0
```

**Risk**: Anyone on your network can access the application.

**Mitigation**:
- Use firewall rules to restrict access
- Deploy behind a reverse proxy (Nginx, Apache) with authentication
- Use VPN for remote access

### 6. HTTPS/SSL

**Local Development**: HTTP is acceptable.

**Production**: Use HTTPS to encrypt data in transit.

**Options**:
- **Reverse Proxy**: Nginx with Let's Encrypt SSL
- **Cloud Deployment**: Streamlit Cloud provides HTTPS automatically
- **Streamlit HTTPS**: Requires SSL certificate and advanced configuration

**Example Nginx reverse proxy**:
```nginx
server {
    listen 443 ssl;
    server_name workshop.example.com;

    ssl_certificate /etc/letsencrypt/live/workshop.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/workshop.example.com/privkey.pem;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

---

## Requirements and Dependencies

All dependencies are listed in `requirements.txt` with pinned versions for reproducibility.

### Core Dependencies

```
streamlit==1.31.0          # Web framework
sqlalchemy==2.0.25         # Database ORM
pandas==2.2.0              # Data processing
numpy==1.26.3              # Numerical computing
plotly==5.18.0             # Interactive visualizations
rapidfuzz==3.6.1           # Fuzzy string matching
scikit-learn==1.4.0        # Machine learning utilities
openpyxl==3.1.2            # Excel export
pytest==8.0.0              # Testing framework
pytest-cov==4.1.0          # Test coverage
python-dotenv==1.0.1       # Environment variable loading
```

### Python Version Requirement

**Minimum**: Python 3.12

**Verification**:
```bash
python --version
# or
python3 --version
```

If Python 3.12 is not installed, download from: https://www.python.org/downloads/

### Installation

**Always use a virtual environment**:
```bash
# Create venv
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (macOS/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Upgrading Dependencies (Advanced)

**Warning**: Upgrading dependencies may introduce breaking changes.

**To upgrade all dependencies**:
```bash
pip install --upgrade -r requirements.txt
```

**To upgrade a single package**:
```bash
pip install --upgrade streamlit
```

**After upgrading, test thoroughly**:
```bash
pytest
streamlit run app.py
```

---

## Troubleshooting Deployment Issues

### FileNotFoundError: Database File Not Found

**Symptom**:
```
FileNotFoundError: Database file not found at: vehicle_service_centre_analytics.db
Please ensure the database file exists or update DATABASE_PATH in .env
```

**Solutions**:

1. **Verify file exists**:
   ```bash
   ls -lh vehicle_service_centre_analytics.db
   ```

2. **Check `.env` configuration**:
   ```bash
   cat .env | grep DATABASE_PATH
   ```

3. **Use absolute path**:
   ```env
   DATABASE_PATH=C:\Full\Path\To\vehicle_service_centre_analytics.db
   ```

4. **Copy database to project root**:
   ```bash
   cp /path/to/vehicle_service_centre_analytics.db .
   ```

---

### ModuleNotFoundError: Missing Dependencies

**Symptom**:
```
ModuleNotFoundError: No module named 'streamlit'
```

**Solutions**:

1. **Ensure virtual environment is activated**:
   ```bash
   # Windows
   .venv\Scripts\activate

   # macOS/Linux
   source .venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify installation**:
   ```bash
   pip list | grep streamlit
   ```

---

### Starlette Version Mismatch

**Symptom**:
```
ImportError: cannot import name 'Starlette' from 'starlette.applications'
```

**Solution**:

Use exact pinned versions from `requirements.txt`:
```bash
# Remove existing installations
pip uninstall -y streamlit starlette

# Reinstall with exact versions
pip install -r requirements.txt
```

---

### All Charts Empty / No Data Displayed

**Symptom**: Application runs but all charts and tables show "No data available"

**Solutions**:

1. **Verify database has data**:
   ```bash
   python config.py
   ```

2. **Check date filters**: Reset date filters to include full data range (2023-02-05 to 2025-05-19)

3. **Enable debug mode**:
   ```env
   DEBUG=True
   ```
   Restart the app and check for error messages.

4. **Verify database schema**:
   ```bash
   sqlite3 vehicle_service_centre_analytics.db ".tables"
   ```
   Should list 14 tables.

---

### Parts Matching Shows 0 Unlinked Issues

**Symptom**: Parts Reconciliation module shows "No unlinked parts issues found"

**Solutions**:

1. **Verify correct database file**: The database should have 48 `parts_issues` with `repair_order_id = NULL`.

2. **Query the database**:
   ```bash
   sqlite3 vehicle_service_centre_analytics.db "SELECT COUNT(*) FROM parts_issues WHERE repair_order_id IS NULL;"
   ```
   Should return `48`.

3. **Check if issues were already matched**: The audit trail `.agents/tasks/match_decisions.jsonl` logs accepted matches, but the database itself is not modified.

---

### Port Already in Use

**Symptom**:
```
OSError: [Errno 48] Address already in use
```

**Solutions**:

1. **Use different port**:
   ```bash
   streamlit run app.py --server.port 8080
   ```

2. **Kill existing Streamlit process**:
   ```bash
   # Windows
   taskkill /F /IM streamlit.exe

   # macOS/Linux
   killall streamlit
   # or find and kill specific process
   lsof -ti:8501 | xargs kill -9
   ```

3. **Restart computer** (if processes cannot be killed)

---

### Streamlit Cloud Deployment Fails

**Symptom**: Deployment fails with error in Streamlit Cloud logs

**Solutions**:

1. **Check requirements.txt**: Ensure all dependencies are listed with versions.

2. **Verify Python version**: Streamlit Cloud uses Python 3.9+ by default. If you need 3.12, create `runtime.txt`:
   ```
   python-3.12
   ```

3. **Check database file**: Ensure it's in the repository and not gitignored (if using Option A).

4. **Review secrets**: Verify all environment variables are set in Streamlit Cloud's Secrets.

5. **Enable debug logs**: Set `DEBUG=true` in secrets and redeploy.

---

### Application Crashes on Startup

**Symptom**: Browser shows "Oh no. 😕" or connection refused

**Solutions**:

1. **Check terminal output**: Read error messages in the terminal where you ran `streamlit run app.py`.

2. **Validate configuration**:
   ```bash
   python config.py
   ```

3. **Test imports**:
   ```bash
   python -c "import streamlit, pandas, plotly; print('OK')"
   ```

4. **Clear Streamlit cache**:
   ```bash
   streamlit cache clear
   ```

5. **Recreate virtual environment**:
   ```bash
   deactivate
   rm -rf .venv
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

---

## Production Deployment Checklist

Before deploying to production:

- [ ] `.env` file is **not** committed to git
- [ ] Database file is **not** committed (if containing sensitive data)
- [ ] `DEBUG=False` in production environment
- [ ] Database file has restricted permissions (600 on Linux/macOS)
- [ ] Application runs behind HTTPS (SSL certificate configured)
- [ ] Firewall rules restrict access to authorized IPs
- [ ] Regular backups of database file are configured
- [ ] Monitoring/logging is set up (application logs, error tracking)
- [ ] Application runs as a non-root user (Linux)
- [ ] Reverse proxy (Nginx/Apache) is configured for production traffic
- [ ] Environment variables are set via secure method (not `.env` file)

---

## Additional Resources

- **Streamlit Documentation**: https://docs.streamlit.io
- **Streamlit Cloud Deployment**: https://docs.streamlit.io/streamlit-community-cloud
- **SQLAlchemy Documentation**: https://docs.sqlalchemy.org
- **Pandas Documentation**: https://pandas.pydata.org/docs
- **Plotly Documentation**: https://plotly.com/python

---

**Workshop Intelligence System Deployment Guide v1.0**  
**Last Updated**: 2025-01-29
