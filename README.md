# SKD Quality Dashboard

Version: v0.1.3

Streamlit dashboard for SKD production and defect analysis.

## What this version includes

- Dark quality dashboard layout inspired by the approved 16:9 concept.
- Monthly production, confirmed defects, confirmed PPM, Straight Rate, Rejudge OK / False NG, and total records.
- Upload page for one defect file and multiple monthly production input files.
- Editable rules page for Rejudge OK / False NG, ManDo classification, and future exclusions.
- Dedicated ManDo Analysis page.
- Details page with Excel export.

## v0.1.3 fixes

- Fixed left navigation visibility by forcing the sidebar to remain expanded.
- Corrected chart/table panel layout. Chart titles no longer create oversized empty boxes above the graphics.
- Table blocks now have their own dark card background.

## How to run

Open PowerShell or CMD in this folder and run:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Or run:

1. `install_requirements.bat`
2. `start.bat`

Then open:

```text
http://localhost:8501
```

## Expected input format

### Defects file

Expected sheet: `QueryData`  
Default important columns:

- `TestTime`
- `model`
- `TestLine`
- `Fault Phenomenon`
- `Maintenance`
- `DutyType`

### Production files

Expected sheet: `ModelData`  
Required columns:

- `model`
- `Input`
- `BadMachine`
- `BeginDate`
- `EndDate`

## Main calculation rules

Confirmed defect = defect record where `Maintenance` does not match Rejudge OK / False NG keywords.

Confirmed PPM = confirmed defects / produced units × 1,000,000.

ManDo defect = confirmed defect where `DutyType` matches ManDo keywords.

ManDo PPM = confirmed ManDo defects / produced units × 1,000,000.


## v0.1.3
- Added visible APP VERSION badge in the main header and sidebar.
- Keeps v0.1.2 layout fixes for sidebar visibility and compact chart panel titles.
