# EPSBot

EPSBot is a Streamlit-based tool for analyzing EPS logs against multiple test-case libraries and generating structured evidence packs.

## Features
- Upload EPS logs in JSON format (array, object, or NDJSON).
- Upload multiple test-case libraries (CSV, XLSX, JSON).
- Apply rules and validate against logs.
- Generate evidence packs as ZIPs organized by library and CaseID.
- Offline Q&A on uploaded documentation using TF-IDF search.

## Setup
```bash
# clone or copy into your workspace
cd EPSBot

# (optional) create virtual environment
python3 -m venv venv
source venv/bin/activate

# install dependencies
pip install -r requirements.txt
```

## Run
```bash
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

## License
MIT
