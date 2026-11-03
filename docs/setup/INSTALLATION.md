# Footprint — Installation & Setup Guide

This guide describes how to set up, configure, and run **footprint** in a development or production environment on Linux (tested on Linux Mint / Ubuntu) and other Unix-like systems.

---

## 1. Prerequisites

- **Operating System:** Linux (Linux Mint 21+, Ubuntu 22.04+), macOS, or Windows WSL2.
- **Python:** Python 3.10, 3.11, or 3.12 (Python 3.12 recommended).
- **RAM:** Minimum 2 GB (4 GB recommended).
- **Git:** Git 2.30+.

---

## 2. Environment Setup

### 2.1 Clone the Repository
```bash
git clone git@github.com:Devanshyadav118/footprint.git
cd footprint
```

### 2.2 Create Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2.3 Install Dependencies
Install production dependencies:
```bash
pip install -r requirements.txt
```

Install development and testing dependencies:
```bash
pip install -r requirements-dev.txt
```

---

## 3. Instagram Authentication Setup

Footprint supports two backend modes for Instagram interaction:

### Option A: Direct Instagrapi Session (Recommended, Free)
Footprint uses a saved Instagram session file to query publicly accessible data without repeated logins.

1. **Interactive Login Script:**
   ```bash
   python scripts/instagrapi_login.py
   ```
   - Enter your Instagram username and password when prompted.
   - If prompted for a 2FA or SMS verification code, enter it interactively.
   - The script creates a session file at `config/instagrapi_session.json`.

2. **Alternative: Browser Session Cookie:**
   If direct login is challenged by Instagram:
   ```bash
   python scripts/set_session.py <your_instagram_sessionid_cookie>
   ```

> [!IMPORTANT]
> The session file `config/instagrapi_session.json` contains active session tokens. It is automatically ignored by `.gitignore`. Never share or commit this file.

### Option B: HikerAPI Token (Optional Third-Party Proxy)
If you prefer using a hosted proxy provider:
1. Copy the credentials template:
   ```bash
   cp config/credentials.ini.example config/credentials.ini
   ```
2. Open `config/credentials.ini` and set your `hikerapi_token`.

---

## 4. Running the Application

### 4.1 Launch the FastAPI Web Service
```bash
uvicorn src.web.app:app --host 127.0.0.1 --port 8000 --reload
```
Open your browser and navigate to:
```
http://127.0.0.1:8000
```

> [!NOTE]
> The server binds strictly to `127.0.0.1` for security to prevent DNS rebinding and external network exposure.

---

## 5. Running Tests

Run the complete automated test suite:
```bash
pytest
```
To run tests with verbose output:
```bash
pytest -v
```
To run a specific test module:
```bash
pytest tests/test_osint_service.py
```
