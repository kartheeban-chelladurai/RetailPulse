# RetailPulse

Retail sales analytics built for CS5402 Big Data Analytics. A Hadoop Streaming job summarises 100,000 transactions from 200 stores, and the results feed a set of matplotlib reports and two dashboards.

**The dataset is synthetic.** A Python script generates it with a fixed seed (42) and dates from 1 to 7 December 2026. It does not describe any real business.

## Live sites

- React: https://retailpulse-w9d.pages.dev
- Streamlit: https://retailpulse-cs5402-dashboard.streamlit.app (sleeps when idle, so the first visit may need a wake-up click)

## Architecture

```mermaid
flowchart LR
    G[generate_dataset.py] --> C[retail_sales.csv]
    C --> H[HDFS]
    H --> M[mapper.py]
    M --> S[Shuffle and sort]
    S --> R[reducer.py]
    R --> T[results.txt]
    T --> D[dashboard.py: 5 charts, 5 CSV reports]
    T --> W[React site]
    T --> P[Streamlit site]
    C --> W
    C --> P
```

The mapper emits eight key-value pairs for each valid sale. The reducer adds them up into 278 totals by store, product, category, hour and day. Both sites read local copies of the CSV and `results.txt`, so they run without Hadoop. On loading, they check that the CSV agrees with the MapReduce transaction count and revenue.

## Folder structure

```text
RetailPulse/
├── hadoop/
│   ├── generate_dataset.py   Creates retail_sales.csv (not committed)
│   ├── mapper.py, reducer.py
│   ├── run_hadoop.ps1        Uploads to HDFS, runs the job, downloads results.txt
│   ├── dashboard.py          Creates reports/ from results.txt
│   ├── requirements.txt      For dashboard.py only
│   ├── results.txt           Output of the Hadoop job
│   └── reports/              5 PNG charts and 5 CSV files
├── react/
│   ├── app.jsx               Dashboard source
│   ├── public/               HTML, CSS, data, React 18 and icons
│   └── build.mjs             Writes the site to dist/ (not committed)
├── streamlit/
│   ├── app.py
│   └── requirements.txt
└── verify.py                 Checks the pipeline and every data copy
```

## Setup

You need Python 3.11 or later and, for the React site, Node.js 18 or later. The project was tested on Windows with Python 3.14.3 and Node.js 24.12. Run every command below in PowerShell from the repository root unless a step says otherwise.

### 1. Hadoop pipeline

Generate the dataset:

```powershell
cd hadoop
python generate_dataset.py
```

To run the job on Hadoop, start HDFS first. The script assumes Hadoop is in `HADOOP_HOME` or `C:\hadoop`.

```powershell
powershell -ExecutionPolicy Bypass -File .\run_hadoop.ps1
```

To try the mapper and reducer without Hadoop, use the first ten transactions. The totals should be 10 transactions and INR 214,390.

```powershell
Get-Content retail_sales.csv -TotalCount 11 | python mapper.py | Sort-Object | python reducer.py
```

Create the charts and CSV reports from `results.txt`:

```powershell
python -m pip install -r requirements.txt
python dashboard.py
```

### 2. React site

```powershell
cd react
npm ci
npm run build
python -m http.server 8080 --directory dist
```

Open http://localhost:8080.

### 3. Streamlit site

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r streamlit/requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit/app.py
```

Open http://localhost:8501.

## Verified results

Run `python verify.py` to regenerate the dataset, run the mapper and reducer locally, and compare the output with these values, an independent calculation, the reports and both sites' data. It needs no extra packages and exits with status 1 if any check fails.

| Measure | Value |
| --- | --- |
| Transactions | 100,000 |
| Mapper records | 800,000 |
| Reducer keys | 278 |
| Total revenue | INR 2,497,708,920 |
| Highest revenue store | S155, INR 16,111,050 |
| Lowest revenue store | S106, INR 9,444,410 |
| Best-selling product | Headphones, 15,485 units |
| Second best-selling product | Keyboard, 15,399 units |
| Peak hour | 00:00, INR 112,317,175 |
| Lowest hour | 16:00, INR 94,576,490 |

| Category | Revenue (INR) |
| --- | --- |
| Electronics | 1,466,622,300 |
| Appliances | 504,524,000 |
| Furniture | 434,452,500 |
| Clothing | 77,560,600 |
| Grocery | 14,549,520 |

No day fell by 10% or more from the day before, so `sales_alerts.csv` contains only its header.

## Hadoop troubleshooting on Windows

**`-files mapper.py,reducer.py` fails.** `hadoop.cmd` passes its arguments through the Windows command processor, which treats a comma as a separator. Hadoop then sees `reducer.py` as an unexpected argument. Passing the files separately got past that error, but packaging stopped with "mapper.py is not readable". The cause of that second error was not established.

**The fix.** `run_hadoop.ps1` leaves out `-files` and gives `-mapper` and `-reducer` absolute paths, worked out from the script's own location. It also sets `mapreduce.framework.name=local`, so both tasks run on the same machine and can read those paths. A multi-node cluster would need the scripts available on every worker.

**Paths with spaces.** Hadoop Streaming splits the mapper command at spaces. Keep the project in a folder such as `C:\Projects\RetailPulse`.

## Third-party code

`react/public` includes React 18.3.1 and Lucide icons, with their licence files.
