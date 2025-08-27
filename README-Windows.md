# EPSBot

EPSBot is a Streamlit-based tool for analyzing EPS logs against multiple test-case libraries and generating structured evidence packs.

## Features
- Upload EPS logs in JSON format (array, object, or NDJSON).
- Upload multiple test-case libraries (CSV, XLSX, JSON).
- Apply rules and validate against logs.
- Generate evidence packs as ZIPs organized by library and CaseID.
- Offline Q&A on uploaded documentation using TF-IDF search.

## Setup (Windows)

1. Open **Command Prompt** or **PowerShell**.
2. Navigate to the project folder:
   ```powershell
   cd Desktop\EPSBot
   ```
3. (Optional but recommended) Create a virtual environment:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```
4. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

## Run
```powershell
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## License
MIT
