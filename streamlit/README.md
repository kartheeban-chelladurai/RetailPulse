# RetailPulse: Streamlit site

From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. Stop the server with Ctrl+C. Streamlit 1.69.0 needs Python 3.11 or later, and this app was tested on Python 3.14.3.

The app reads the synthetic dataset and the MapReduce totals from this folder. It does not connect to Hadoop.
