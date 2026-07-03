import json
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, Union

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP_VERSION = "v0.1.3"
APP_TITLE = "SKD Quality Dashboard"
BASE_DIR = Path(__file__).parent
CONFIG_PATH = BASE_DIR / "config" / "rules.json"
SAMPLE_DEFECTS_DIR = BASE_DIR / "sample_data" / "defects"
SAMPLE_PRODUCTION_DIR = BASE_DIR / "sample_data" / "production"

THEME = {
    "bg": "#07111f",
    "panel": "#0d1b2d",
    "panel2": "#10243a",
    "line": "#203a55",
    "text": "#f7fbff",
    "muted": "#9fb0c0",
    "blue": "#19a8ff",
    "green": "#4cd964",
    "yellow": "#ffcc00",
    "red": "#ff3b30",
    "purple": "#b577ff",
    "orange": "#ff7a45",
}

DEFAULT_RULES = {
    "date_column": "TestTime",
    "model_column": "model",
    "line_column": "TestLine",
    "phenomenon_column": "Fault Phenomenon",
    "rejudge_column": "Maintenance",
    "rejudge_keywords": ["Re-Judge Ok", "Rejudge OK", "rejudge ok"],
    "duty_type_column": "DutyType",
    "mando_keywords": ["mando", "man do", "man-do", "man_do", "ManDo"],
    "ignore_defects_outside_production_months": True,
    "exclude_phenomenon_keywords": [],
    "exclude_model_keywords": [],
    "exclude_line_keywords": [],
    "minimum_model_input_for_priority": 100,
}

MONTH_ORDER = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}

# -----------------------------
# Page setup and styling
# -----------------------------
st.set_page_config(page_title=APP_TITLE, layout="wide", initial_sidebar_state="expanded")

CUSTOM_CSS = f"""
<style>
    :root {{
        --bg: {THEME['bg']};
        --panel: {THEME['panel']};
        --panel2: {THEME['panel2']};
        --line: {THEME['line']};
        --text: {THEME['text']};
        --muted: {THEME['muted']};
        --blue: {THEME['blue']};
        --green: {THEME['green']};
        --yellow: {THEME['yellow']};
        --red: {THEME['red']};
        --purple: {THEME['purple']};
        --orange: {THEME['orange']};
    }}

    .stApp {{
        background: radial-gradient(circle at top left, #0d243a 0, #07111f 42%, #030914 100%);
        color: var(--text);
    }}

    header, footer, #MainMenu {{visibility: hidden;}}
    .block-container {{
        padding-top: 1.2rem !important;
        padding-bottom: 1rem !important;
        max-width: 100% !important;
    }}

    section[data-testid="stSidebar"] {{
        background: linear-gradient(180deg, #06101d 0%, #081827 100%);
        border-right: 1px solid rgba(79, 145, 194, 0.22);
    }}
    section[data-testid="stSidebar"] * {{ color: var(--text) !important; }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label {{
        background: transparent;
        border-radius: 10px;
        padding: 0.4rem 0.6rem;
        margin: 0.12rem 0;
    }}
    section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
        background: rgba(25, 168, 255, 0.14);
    }}

    .sidebar-logo {{
        font-size: 3.0rem;
        line-height: 2.6rem;
        font-weight: 900;
        letter-spacing: -0.12rem;
        color: var(--blue);
        margin: 0.3rem 0 0.1rem 0;
    }}
    .sidebar-subtitle {{
        font-size: 0.78rem;
        color: var(--muted);
        letter-spacing: 0.05rem;
        margin-bottom: 1.25rem;
    }}
    .sidebar-footer {{
        border-top: 1px solid rgba(255,255,255,0.12);
        padding-top: 0.85rem;
        margin-top: 1.2rem;
        color: var(--muted);
        font-size: 0.78rem;
    }}

    h1, h2, h3, h4, h5, h6, p, span, label {{ color: var(--text); }}
    h1 {{ font-size: 1.65rem !important; margin-bottom: 0.15rem !important; }}
    h2 {{ font-size: 1.1rem !important; margin-top: 0.5rem !important; }}
    h3 {{ font-size: 0.98rem !important; }}

    .top-title {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        margin-bottom: 0.25rem;
    }}
    .title-block .main-title {{
        font-size: 1.65rem;
        font-weight: 800;
        line-height: 1.1;
    }}
    .title-block .sub-title {{
        font-size: 0.98rem;
        color: var(--text);
        opacity: 0.92;
        margin-top: 0.2rem;
    }}
    .title-block .period {{
        font-size: 0.82rem;
        color: var(--muted);
        margin-top: 0.12rem;
    }}
    .last-update {{
        text-align: right;
        font-size: 0.78rem;
        color: var(--muted);
    }}

    div[data-testid="stSelectbox"] > div, div[data-testid="stMultiSelect"] > div, div[data-testid="stDateInput"] > div {{
        background: rgba(7, 18, 33, 0.92) !important;
        border: 1px solid rgba(80, 140, 190, 0.45) !important;
        border-radius: 8px !important;
        color: var(--text) !important;
    }}
    div[data-baseweb="select"] * {{ color: var(--text) !important; }}
    div[data-testid="stFileUploader"] section {{
        background: rgba(10, 25, 42, 0.75);
        border: 1px dashed rgba(25, 168, 255, 0.55);
        border-radius: 14px;
    }}
    .stButton > button, .stDownloadButton > button {{
        background: linear-gradient(135deg, #0b75bb, #1599e8) !important;
        border: 1px solid rgba(255,255,255,0.18) !important;
        border-radius: 10px !important;
        color: white !important;
        font-weight: 700 !important;
        padding: 0.52rem 0.85rem !important;
    }}
    .stButton > button:hover, .stDownloadButton > button:hover {{
        filter: brightness(1.1);
        border-color: rgba(25,168,255,0.95) !important;
    }}

    .kpi-card {{
        background: linear-gradient(145deg, rgba(16, 36, 58, 0.96), rgba(9, 23, 38, 0.96));
        border: 1px solid rgba(82, 139, 179, 0.18);
        border-radius: 14px;
        padding: 1.0rem 1.05rem;
        min-height: 104px;
        display: flex;
        gap: 0.95rem;
        align-items: center;
        box-shadow: 0 16px 40px rgba(0,0,0,0.22);
    }}
    .kpi-icon {{
        width: 48px;
        height: 48px;
        border-radius: 50%;
        display: grid;
        place-items: center;
        font-size: 1.55rem;
        font-weight: 900;
        color: white;
        background: rgba(25,168,255,0.2);
    }}
    .kpi-label {{
        font-size: 0.76rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.03rem;
        margin-bottom: 0.25rem;
    }}
    .kpi-value {{
        font-size: 1.85rem;
        font-weight: 800;
        line-height: 1.1;
        color: white;
        white-space: nowrap;
    }}
    .kpi-sub {{
        font-size: 0.78rem;
        color: rgba(255,255,255,0.78);
        margin-top: 0.35rem;
    }}

    .panel {{
        background: linear-gradient(145deg, rgba(16, 36, 58, 0.96), rgba(8, 23, 38, 0.98));
        border: 1px solid rgba(82, 139, 179, 0.18);
        border-radius: 14px;
        padding: 0.9rem 0.95rem;
        min-height: 100px;
        box-shadow: 0 16px 40px rgba(0,0,0,0.22);
    }}
    .panel-title {{
        color: white;
        font-size: 0.92rem;
        font-weight: 800;
        margin-bottom: 0.55rem;
        text-transform: uppercase;
    }}
    .note {{ color: var(--muted); font-size: 0.78rem; }}
    .small-muted {{ color: var(--muted); font-size: 0.75rem; }}
    .version-badge {{
        display: inline-block;
        margin-top: 0.40rem;
        padding: 0.22rem 0.55rem;
        border-radius: 999px;
        background: rgba(25,168,255,0.16);
        border: 1px solid rgba(25,168,255,0.48);
        color: #d9f2ff;
        font-size: 0.78rem;
        font-weight: 800;
        letter-spacing: 0.02rem;
    }}
    .sidebar-version-badge {{
        display: block;
        width: fit-content;
        margin: 0.25rem 0 1.0rem 0;
        padding: 0.18rem 0.48rem;
        border-radius: 999px;
        background: rgba(76,217,100,0.14);
        border: 1px solid rgba(76,217,100,0.42);
        color: #bdf8c8 !important;
        font-size: 0.72rem;
        font-weight: 850;
    }}

    .data-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 0.78rem;
        color: white;
    }}
    .data-table th {{
        color: #d9f2ff;
        font-size: 0.74rem;
        font-weight: 700;
        text-align: left;
        border-bottom: 1px solid rgba(25,168,255,0.5);
        padding: 0.38rem 0.32rem;
    }}
    .data-table td {{
        border-bottom: 1px solid rgba(255,255,255,0.07);
        padding: 0.35rem 0.32rem;
        vertical-align: middle;
    }}
    .data-table tr:hover td {{ background: rgba(25,168,255,0.08); }}
    .data-table .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .pill-red, .pill-yellow, .pill-green {{
        border-radius: 3px;
        padding: 0.08rem 0.35rem;
        font-weight: 800;
        color: white;
        display: inline-block;
        min-width: 58px;
        text-align: right;
    }}
    .pill-red {{ background: rgba(255, 59, 48, 0.85); }}
    .pill-yellow {{ background: rgba(255, 204, 0, 0.72); color: #07111f; }}
    .pill-green {{ background: rgba(76, 217, 100, 0.72); color: #07111f; }}
    .bar-cell {{ display:flex; align-items:center; gap:0.5rem; justify-content:flex-end; }}
    .mini-bar-bg {{ width: 78px; height: 12px; border-radius: 3px; background: rgba(255,255,255,0.08); overflow:hidden; }}
    .mini-bar {{ height: 100%; border-radius: 3px; }}

    div[data-testid="stMetricValue"], div[data-testid="stMetricLabel"] {{ color: white !important; }}

    .footer-source {{
        color: var(--muted);
        font-size: 0.76rem;
        margin-top: 0.6rem;
    }}

    /* v0.1.3: force the left navigation to remain visible and fix chart panel sizing. */
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"][aria-expanded="true"],
    section[data-testid="stSidebar"][aria-expanded="false"] {{
        visibility: visible !important;
        display: block !important;
        min-width: 214px !important;
        max-width: 214px !important;
        width: 214px !important;
        transform: translateX(0) !important;
        margin-left: 0 !important;
    }}
    section[data-testid="stSidebar"] > div:first-child {{
        min-width: 214px !important;
        max-width: 214px !important;
        width: 214px !important;
        padding: 1.0rem 0.75rem !important;
    }}
    div[data-testid="collapsedControl"] {{ display: none !important; }}

    .section-title {{
        color: white;
        font-size: 0.88rem;
        font-weight: 850;
        text-transform: uppercase;
        margin: 0.25rem 0 0.35rem 0.05rem;
        letter-spacing: 0.01rem;
    }}

    /* Plotly creates its own iframe-like component, so the card must style the real chart container, not an open HTML div. */
    div[data-testid="stPlotlyChart"] {{
        background: linear-gradient(145deg, rgba(16, 36, 58, 0.96), rgba(8, 23, 38, 0.98));
        border: 1px solid rgba(82, 139, 179, 0.18);
        border-radius: 14px;
        padding: 0.38rem 0.45rem 0.2rem 0.45rem;
        box-shadow: 0 16px 40px rgba(0,0,0,0.22);
    }}
    .table-panel {{
        background: linear-gradient(145deg, rgba(16, 36, 58, 0.96), rgba(8, 23, 38, 0.98));
        border: 1px solid rgba(82, 139, 179, 0.18);
        border-radius: 14px;
        padding: 0.7rem 0.78rem;
        box-shadow: 0 16px 40px rgba(0,0,0,0.22);
    }}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# -----------------------------
# Helpers
# -----------------------------
def fmt_int(x: Any) -> str:
    try:
        if pd.isna(x):
            return "-"
        return f"{int(round(float(x))):,}"
    except Exception:
        return "-"


def fmt_ppm(x: Any) -> str:
    try:
        if pd.isna(x) or x == float("inf"):
            return "-"
        return f"{int(round(float(x))):,}"
    except Exception:
        return "-"


def fmt_pct(x: Any, digits: int = 2) -> str:
    try:
        if pd.isna(x):
            return "-"
        return f"{float(x):.{digits}f}%"
    except Exception:
        return "-"


def safe_div(num: Any, den: Any) -> float:
    try:
        den = float(den)
        if den == 0 or pd.isna(den):
            return float("nan")
        return float(num) / den
    except Exception:
        return float("nan")


def month_label(dt: pd.Timestamp) -> str:
    if pd.isna(dt):
        return "Unknown"
    return f"{MONTH_ORDER[int(dt.month)]}/{int(dt.year)}"


def normalize_text_series(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.strip()


def contains_any(series: pd.Series, keywords: Iterable[str]) -> pd.Series:
    keywords = [str(k).strip() for k in keywords if str(k).strip()]
    if not keywords:
        return pd.Series(False, index=series.index)
    text = normalize_text_series(series).str.lower()
    mask = pd.Series(False, index=series.index)
    for kw in keywords:
        mask |= text.str.contains(str(kw).lower(), regex=False, na=False)
    return mask


def normalized_compact_text(series: pd.Series) -> pd.Series:
    """Normalize text for classification keywords that may include spaces, hyphens or underscores."""
    return normalize_text_series(series).str.lower().str.replace(r"[^a-z0-9]+", "", regex=True)


def contains_any_compact(series: pd.Series, keywords: Iterable[str]) -> pd.Series:
    """Match keywords after removing spaces, hyphens and punctuation.

    Example: Man Do, Man-do, Man_Do and Mando are all normalized to mando.
    """
    compact_keywords = []
    for kw in keywords:
        key = str(kw).strip().lower()
        key = pd.Series([key]).str.replace(r"[^a-z0-9]+", "", regex=True).iloc[0]
        if key:
            compact_keywords.append(key)
    if not compact_keywords:
        return pd.Series(False, index=series.index)
    text = normalized_compact_text(series)
    mask = pd.Series(False, index=series.index)
    for key in compact_keywords:
        mask |= text.str.contains(key, regex=False, na=False)
    return mask


def load_rules() -> Dict[str, Any]:
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            return {**DEFAULT_RULES, **loaded}
        except Exception:
            return DEFAULT_RULES.copy()
    return DEFAULT_RULES.copy()


def save_rules(rules: Dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf-8")


def source_name(source: Any) -> str:
    if isinstance(source, (str, Path)):
        return Path(source).name
    return getattr(source, "name", "uploaded_file")


def source_bytes(source: Any) -> Union[str, BytesIO]:
    if isinstance(source, (str, Path)):
        return str(source)
    if hasattr(source, "getvalue"):
        return BytesIO(source.getvalue())
    raise TypeError(f"Unsupported file source: {type(source)}")


def read_excel_sheet(source: Any, preferred_sheet: Optional[str] = None) -> pd.DataFrame:
    io_obj = source_bytes(source)
    xls = pd.ExcelFile(io_obj)
    sheet = preferred_sheet if preferred_sheet in xls.sheet_names else xls.sheet_names[0]
    return pd.read_excel(source_bytes(source), sheet_name=sheet)


def read_excel_flexible(source: Any, preferred_sheet: Optional[str], required_cols: List[str]) -> pd.DataFrame:
    io_obj = source_bytes(source)
    xls = pd.ExcelFile(io_obj)
    sheet_names = xls.sheet_names
    candidates = []
    if preferred_sheet and preferred_sheet in sheet_names:
        candidates.append(preferred_sheet)
    candidates.extend([s for s in sheet_names if s not in candidates])

    for sheet in candidates:
        df = pd.read_excel(source_bytes(source), sheet_name=sheet)
        clean_cols = {str(c).strip(): c for c in df.columns}
        if all(col in clean_cols for col in required_cols):
            df = df.rename(columns={clean_cols[col]: col for col in required_cols})
            df["_source_sheet"] = sheet
            return df
    raise ValueError(f"Could not find required columns {required_cols} in {source_name(source)}")


@st.cache_data(show_spinner=False)
def load_sample_paths() -> Tuple[List[str], List[str]]:
    defects = sorted(str(p) for p in SAMPLE_DEFECTS_DIR.glob("*.xls*"))
    production = sorted(str(p) for p in SAMPLE_PRODUCTION_DIR.glob("*.xls*"))
    return defects, production


def load_production(files: List[Any]) -> pd.DataFrame:
    records = []
    for file in files:
        df = read_excel_flexible(file, preferred_sheet="ModelData", required_cols=["model", "Input", "BadMachine", "BeginDate", "EndDate"])
        df = df.copy()
        df["model"] = normalize_text_series(df["model"])
        df["Input"] = pd.to_numeric(df["Input"], errors="coerce").fillna(0)
        df["BadMachine"] = pd.to_numeric(df["BadMachine"], errors="coerce").fillna(0)
        df["BeginDate"] = pd.to_datetime(df["BeginDate"], errors="coerce")
        df["EndDate"] = pd.to_datetime(df["EndDate"], errors="coerce")
        df["month_start"] = df["BeginDate"].dt.to_period("M").dt.to_timestamp()
        df["month_label"] = df["month_start"].apply(month_label)
        df["source_file"] = source_name(file)
        keep = ["source_file", "model", "Input", "BadMachine", "BeginDate", "EndDate", "month_start", "month_label"]
        records.append(df[keep])
    if not records:
        return pd.DataFrame(columns=["source_file", "model", "Input", "BadMachine", "BeginDate", "EndDate", "month_start", "month_label"])
    out = pd.concat(records, ignore_index=True)
    out = out[out["model"].astype(str).str.len() > 0].copy()
    return out


def load_defects(file: Any, rules: Dict[str, Any], production_months: Optional[List[pd.Timestamp]] = None) -> pd.DataFrame:
    df = read_excel_sheet(file, preferred_sheet="QueryData").copy()
    date_col = rules.get("date_column", "TestTime")
    model_col = rules.get("model_column", "model")
    line_col = rules.get("line_column", "TestLine")
    phen_col = rules.get("phenomenon_column", "Fault Phenomenon")
    rejudge_col = rules.get("rejudge_column", "Maintenance")
    duty_col = rules.get("duty_type_column", "DutyType")

    missing = [c for c in [date_col, model_col, line_col, phen_col, rejudge_col] if c not in df.columns]
    if missing:
        raise ValueError(f"Missing expected columns in defects file: {missing}")

    df["date"] = pd.to_datetime(df[date_col], errors="coerce")
    df = df[df["date"].notna()].copy()
    df["month_start"] = df["date"].dt.to_period("M").dt.to_timestamp()
    df["month_label"] = df["month_start"].apply(month_label)
    df["model"] = normalize_text_series(df[model_col])
    df["line"] = normalize_text_series(df[line_col])
    df["phenomenon"] = normalize_text_series(df[phen_col]).replace("", "Unknown")
    df["rejudge_text"] = normalize_text_series(df[rejudge_col])
    df["duty_type"] = normalize_text_series(df[duty_col]) if duty_col in df.columns else pd.Series("Unknown", index=df.index)

    if rules.get("ignore_defects_outside_production_months", True) and production_months:
        months = set(pd.to_datetime(production_months).to_period("M").to_timestamp())
        df = df[df["month_start"].isin(months)].copy()

    exclusion_mask = pd.Series(False, index=df.index)
    exclusion_mask |= contains_any(df["phenomenon"], rules.get("exclude_phenomenon_keywords", []))
    exclusion_mask |= contains_any(df["model"], rules.get("exclude_model_keywords", []))
    exclusion_mask |= contains_any(df["line"], rules.get("exclude_line_keywords", []))
    df["excluded_by_rule"] = exclusion_mask
    df = df[~df["excluded_by_rule"]].copy()

    df["is_rejudge"] = contains_any(df["rejudge_text"], rules.get("rejudge_keywords", []))
    df["is_confirmed"] = ~df["is_rejudge"]
    df["is_mando"] = contains_any_compact(df["duty_type"], rules.get("mando_keywords", []))
    df["source_file"] = source_name(file)
    return df


def build_dataset(defects_source: Any, production_sources: List[Any], rules: Dict[str, Any]) -> Dict[str, pd.DataFrame]:
    production = load_production(production_sources)
    production_months = list(production["month_start"].dropna().sort_values().unique())
    defects = load_defects(defects_source, rules, production_months=production_months)
    return {"production": production, "defects": defects}


def apply_dashboard_filters(dataset: Dict[str, pd.DataFrame], month_filter: str, model_filter: str, line_filter: str, defect_filter: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    production = dataset["production"].copy()
    defects = dataset["defects"].copy()

    if month_filter != "All":
        production = production[production["month_label"] == month_filter]
        defects = defects[defects["month_label"] == month_filter]
    if model_filter != "All":
        production = production[production["model"] == model_filter]
        defects = defects[defects["model"] == model_filter]
    if line_filter != "All":
        defects = defects[defects["line"] == line_filter]
    if defect_filter != "All":
        defects = defects[defects["phenomenon"] == defect_filter]
    return production, defects


def summarize_monthly(production: pd.DataFrame, defects: pd.DataFrame) -> pd.DataFrame:
    prod = production.groupby(["month_start", "month_label"], as_index=False).agg(
        produced=("Input", "sum"),
        bad_machine=("BadMachine", "sum"),
    )
    if defects.empty:
        defect_summary = pd.DataFrame(columns=["month_start", "records", "rejudge_ok", "confirmed_defects"])
    else:
        defect_summary = defects.groupby("month_start", as_index=False).agg(
            records=("phenomenon", "size"),
            rejudge_ok=("is_rejudge", "sum"),
            confirmed_defects=("is_confirmed", "sum"),
        )
    out = prod.merge(defect_summary, on="month_start", how="left")
    for c in ["records", "rejudge_ok", "confirmed_defects"]:
        out[c] = out[c].fillna(0).astype(int)
    out["straight_rate"] = (1 - out["bad_machine"].apply(float) / out["produced"].replace(0, pd.NA).apply(float)) * 100
    out["confirmed_rate"] = out.apply(lambda r: safe_div(r["confirmed_defects"], r["produced"]) * 100, axis=1)
    out["ppm_confirmed"] = out.apply(lambda r: safe_div(r["confirmed_defects"], r["produced"]) * 1_000_000, axis=1)
    out["bad_machine_ppm"] = out.apply(lambda r: safe_div(r["bad_machine"], r["produced"]) * 1_000_000, axis=1)
    return out.sort_values("month_start")


def summarize_model(production: pd.DataFrame, defects: pd.DataFrame) -> pd.DataFrame:
    prod = production.groupby("model", as_index=False).agg(produced=("Input", "sum"), bad_machine=("BadMachine", "sum"))
    conf = defects[defects["is_confirmed"]].groupby("model", as_index=False).size().rename(columns={"size": "confirmed_defects"})
    out = prod.merge(conf, on="model", how="left")
    out["confirmed_defects"] = out["confirmed_defects"].fillna(0).astype(int)
    out["ppm"] = out.apply(lambda r: safe_div(r["confirmed_defects"], r["produced"]) * 1_000_000, axis=1)
    out["rate"] = out.apply(lambda r: safe_div(r["confirmed_defects"], r["produced"]) * 100, axis=1)
    return out.sort_values(["confirmed_defects", "ppm"], ascending=[False, False])


def summarize_mando_monthly(production: pd.DataFrame, defects: pd.DataFrame) -> pd.DataFrame:
    prod = production.groupby(["month_start", "month_label"], as_index=False).agg(produced=("Input", "sum"))
    if defects.empty:
        conf = pd.DataFrame(columns=["month_start", "confirmed_defects", "mando_defects"])
    else:
        confirmed = defects[defects["is_confirmed"]].groupby("month_start", as_index=False).size().rename(columns={"size": "confirmed_defects"})
        mando = defects[defects["is_confirmed"] & defects["is_mando"]].groupby("month_start", as_index=False).size().rename(columns={"size": "mando_defects"})
        conf = confirmed.merge(mando, on="month_start", how="outer")
    out = prod.merge(conf, on="month_start", how="left")
    for c in ["confirmed_defects", "mando_defects"]:
        out[c] = out[c].fillna(0).astype(int)
    out["mando_ppm"] = out.apply(lambda r: safe_div(r["mando_defects"], r["produced"]) * 1_000_000, axis=1)
    out["mando_share"] = out.apply(lambda r: safe_div(r["mando_defects"], r["confirmed_defects"]) * 100, axis=1)
    return out.sort_values("month_start")


def summarize_mando_model(production: pd.DataFrame, defects: pd.DataFrame) -> pd.DataFrame:
    prod = production.groupby("model", as_index=False).agg(produced=("Input", "sum"))
    if defects.empty:
        conf = pd.DataFrame(columns=["model", "confirmed_defects", "mando_defects"])
    else:
        confirmed = defects[defects["is_confirmed"]].groupby("model", as_index=False).size().rename(columns={"size": "confirmed_defects"})
        mando = defects[defects["is_confirmed"] & defects["is_mando"]].groupby("model", as_index=False).size().rename(columns={"size": "mando_defects"})
        conf = confirmed.merge(mando, on="model", how="outer")
    out = prod.merge(conf, on="model", how="left")
    for c in ["confirmed_defects", "mando_defects"]:
        out[c] = out[c].fillna(0).astype(int)
    out["mando_ppm"] = out.apply(lambda r: safe_div(r["mando_defects"], r["produced"]) * 1_000_000, axis=1)
    out["mando_share"] = out.apply(lambda r: safe_div(r["mando_defects"], r["confirmed_defects"]) * 100, axis=1)
    return out.sort_values(["mando_ppm", "mando_defects"], ascending=[False, False])


def summarize_mando_phenomena(defects: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    mando = defects[defects["is_confirmed"] & defects["is_mando"]]
    if mando.empty:
        return pd.DataFrame(columns=["phenomenon", "mando_qty", "share"])
    out = mando.groupby("phenomenon", as_index=False).size().rename(columns={"size": "mando_qty"})
    total = out["mando_qty"].sum()
    out["share"] = out["mando_qty"].apply(lambda x: safe_div(x, total) * 100)
    out = out.sort_values("mando_qty", ascending=False)
    top = out.head(top_n).copy()
    if len(out) > top_n:
        others = pd.DataFrame([{"phenomenon": "Others", "mando_qty": out.iloc[top_n:]["mando_qty"].sum(), "share": out.iloc[top_n:]["share"].sum()}])
        top = pd.concat([top, others], ignore_index=True)
    return top


def summarize_mando_line(defects: pd.DataFrame) -> pd.DataFrame:
    mando = defects[defects["is_confirmed"] & defects["is_mando"]]
    if mando.empty:
        return pd.DataFrame(columns=["line", "mando_defects", "share"])
    out = mando.groupby("line", as_index=False).size().rename(columns={"size": "mando_defects"})
    total = out["mando_defects"].sum()
    out["share"] = out["mando_defects"].apply(lambda x: safe_div(x, total) * 100)
    return out.sort_values("mando_defects", ascending=False)


def summarize_line(defects: pd.DataFrame) -> pd.DataFrame:
    if defects.empty:
        return pd.DataFrame(columns=["line", "records", "rejudge_ok", "confirmed_defects", "share"])
    out = defects.groupby("line", as_index=False).agg(
        records=("phenomenon", "size"),
        rejudge_ok=("is_rejudge", "sum"),
        confirmed_defects=("is_confirmed", "sum"),
    )
    total_conf = out["confirmed_defects"].sum()
    out["share"] = out["confirmed_defects"].apply(lambda x: safe_div(x, total_conf) * 100)
    return out.sort_values("confirmed_defects", ascending=False)


def summarize_phenomena(defects: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    conf = defects[defects["is_confirmed"]]
    if conf.empty:
        return pd.DataFrame(columns=["phenomenon", "qty", "share"])
    out = conf.groupby("phenomenon", as_index=False).size().rename(columns={"size": "qty"})
    total = out["qty"].sum()
    out["share"] = out["qty"].apply(lambda x: safe_div(x, total) * 100)
    out = out.sort_values("qty", ascending=False)
    top = out.head(top_n).copy()
    if len(out) > top_n:
        others = pd.DataFrame([{"phenomenon": "Others", "qty": out.iloc[top_n:]["qty"].sum(), "share": out.iloc[top_n:]["share"].sum()}])
        top = pd.concat([top, others], ignore_index=True)
    return top


def summarize_daily(defects: pd.DataFrame) -> pd.DataFrame:
    conf = defects[defects["is_confirmed"]].copy()
    if conf.empty:
        return pd.DataFrame(columns=["day", "confirmed_defects"])
    conf["day"] = conf["date"].dt.date
    return conf.groupby("day", as_index=False).size().rename(columns={"size": "confirmed_defects"})


def overall_kpis(production: pd.DataFrame, defects: pd.DataFrame) -> Dict[str, Any]:
    produced = production["Input"].sum() if not production.empty else 0
    bad_machine = production["BadMachine"].sum() if not production.empty else 0
    records = len(defects)
    rejudge = int(defects["is_rejudge"].sum()) if not defects.empty else 0
    confirmed = int(defects["is_confirmed"].sum()) if not defects.empty else 0
    return {
        "produced": produced,
        "bad_machine": bad_machine,
        "records": records,
        "rejudge": rejudge,
        "confirmed": confirmed,
        "ppm": safe_div(confirmed, produced) * 1_000_000,
        "straight_rate": (1 - safe_div(bad_machine, produced)) * 100 if produced else float("nan"),
        "rejudge_rate": safe_div(rejudge, records) * 100,
    }


def plot_layout(fig: go.Figure, height: int = 310, show_legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#f7fbff", size=11),
        margin=dict(l=35, r=30, t=10, b=35),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=11)),
        showlegend=show_legend,
        hoverlabel=dict(bgcolor="#10243a", bordercolor="#3a6f96", font=dict(color="white")),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, tickfont=dict(color="#f7fbff"), title_font=dict(color="#f7fbff"))
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.08)", zeroline=False, tickfont=dict(color="#f7fbff"), title_font=dict(color="#f7fbff"))
    return fig


def chart_monthly_combo(monthly: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=monthly["month_label"], y=monthly["produced"], name="Produced (un)", marker_color=THEME["blue"], opacity=0.78, text=monthly["produced"].apply(fmt_int), textposition="outside"))
    fig.add_trace(go.Bar(x=monthly["month_label"], y=monthly["confirmed_defects"], name="Confirmed defects", marker_color=THEME["green"], opacity=0.78, text=monthly["confirmed_defects"].apply(fmt_int), textposition="outside"))
    fig.add_trace(go.Scatter(x=monthly["month_label"], y=monthly["ppm_confirmed"], name="Confirmed PPM", yaxis="y2", mode="lines+markers+text", marker=dict(size=8, color=THEME["yellow"]), line=dict(width=3, color=THEME["yellow"]), text=monthly["ppm_confirmed"].apply(fmt_ppm), textposition="top center"))
    fig.update_layout(
        barmode="group",
        yaxis=dict(title="Units"),
        yaxis2=dict(title="PPM", overlaying="y", side="right", gridcolor="rgba(0,0,0,0)", tickfont=dict(color="#f7fbff")),
    )
    return plot_layout(fig, height=300, show_legend=True)


def chart_ppm_line(monthly: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=monthly["month_label"], y=monthly["ppm_confirmed"], mode="lines+markers+text", name="Confirmed PPM", marker=dict(size=8, color=THEME["blue"]), line=dict(width=3, color=THEME["blue"]), text=monthly["ppm_confirmed"].apply(fmt_ppm), textposition="top center"))
    fig.update_yaxes(title="PPM")
    return plot_layout(fig, height=300, show_legend=False)


def chart_status_donut(kpis: Dict[str, Any]) -> go.Figure:
    labels = ["Rejudge OK / False NG", "Confirmed defects"]
    values = [kpis["rejudge"], kpis["confirmed"]]
    fig = go.Figure(data=[go.Pie(labels=labels, values=values, hole=0.58, marker=dict(colors=[THEME["green"], THEME["red"]]), textinfo="none")])
    fig.update_layout(
        annotations=[dict(text=f"<b>{fmt_int(kpis['records'])}</b><br>Total", x=0.5, y=0.5, font_size=21, showarrow=False, font_color="white")],
        legend=dict(orientation="v", y=0.52, x=1.0, font=dict(size=11)),
    )
    return plot_layout(fig, height=300, show_legend=True)


def chart_daily(daily: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if not daily.empty:
        fig.add_trace(go.Scatter(x=daily["day"], y=daily["confirmed_defects"], mode="lines", name="Confirmed defects", line=dict(width=2.2, color=THEME["green"]), fill="tozeroy", fillcolor="rgba(76, 217, 100, 0.10)"))
    fig.update_yaxes(title="Qty")
    return plot_layout(fig, height=255, show_legend=False)


def chart_rejudge(monthly: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(y=monthly["month_label"], x=monthly["rejudge_ok"], orientation="h", name="Rejudge OK / False NG", marker_color=THEME["green"], text=monthly["rejudge_ok"].apply(fmt_int), textposition="inside"))
    fig.add_trace(go.Bar(y=monthly["month_label"], x=monthly["confirmed_defects"], orientation="h", name="Confirmed defects", marker_color=THEME["red"], text=monthly["confirmed_defects"].apply(fmt_int), textposition="inside"))
    fig.update_layout(barmode="stack")
    return plot_layout(fig, height=255, show_legend=True)


def chart_mando_monthly(mando_monthly: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=mando_monthly["month_label"], y=mando_monthly["mando_defects"], name="ManDo defects", marker_color=THEME["orange"], opacity=0.78, text=mando_monthly["mando_defects"].apply(fmt_int), textposition="outside"))
    fig.add_trace(go.Scatter(x=mando_monthly["month_label"], y=mando_monthly["mando_ppm"], name="ManDo PPM", yaxis="y2", mode="lines+markers+text", marker=dict(size=8, color=THEME["yellow"]), line=dict(width=3, color=THEME["yellow"]), text=mando_monthly["mando_ppm"].apply(fmt_ppm), textposition="top center"))
    fig.update_layout(
        yaxis=dict(title="Defects"),
        yaxis2=dict(title="PPM", overlaying="y", side="right", gridcolor="rgba(0,0,0,0)", tickfont=dict(color="#f7fbff")),
    )
    return plot_layout(fig, height=315, show_legend=True)


def chart_mando_share(mando_monthly: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=mando_monthly["month_label"], y=mando_monthly["mando_share"], mode="lines+markers+text", name="ManDo share", marker=dict(size=8, color=THEME["purple"]), line=dict(width=3, color=THEME["purple"]), text=mando_monthly["mando_share"].apply(lambda x: fmt_pct(x, 1)), textposition="top center"))
    fig.update_yaxes(title="% of confirmed defects", ticksuffix="%")
    return plot_layout(fig, height=315, show_legend=False)


def chart_mando_model(mando_model: pd.DataFrame, min_input: int = 100, top_n: int = 10) -> go.Figure:
    data = mando_model[mando_model["produced"] >= min_input].sort_values("mando_ppm", ascending=True).tail(top_n)
    fig = go.Figure()
    fig.add_trace(go.Bar(y=data["model"], x=data["mando_ppm"], orientation="h", name="ManDo PPM", marker_color=THEME["blue"], text=data["mando_ppm"].apply(fmt_ppm), textposition="outside"))
    fig.update_xaxes(title="PPM")
    return plot_layout(fig, height=350, show_legend=False)


def chart_mando_phenomena(mando_phenomena: pd.DataFrame) -> go.Figure:
    data = mando_phenomena.sort_values("mando_qty", ascending=True).tail(10)
    fig = go.Figure()
    fig.add_trace(go.Bar(y=data["phenomenon"], x=data["mando_qty"], orientation="h", name="ManDo defects", marker_color=THEME["red"], text=data["mando_qty"].apply(fmt_int), textposition="outside"))
    fig.update_xaxes(title="Qty")
    return plot_layout(fig, height=350, show_legend=False)


def kpi_card(label: str, value: str, subtitle: str, icon: str, color: str) -> str:
    return f"""
    <div class="kpi-card">
        <div class="kpi-icon" style="background: radial-gradient(circle, {color}55, {color}22); color: {color};">{icon}</div>
        <div>
            <div class="kpi-label" style="color:{color};">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{subtitle}</div>
        </div>
    </div>
    """


def panel_start(title: str) -> None:
    # Do not open an HTML wrapper around Streamlit components.
    # Streamlit components are rendered as independent blocks; an open <div>
    # creates an empty oversized card above charts. Instead, show a compact
    # title and style the actual Plotly/table containers via CSS.
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def panel_end() -> None:
    return None


def render_dataframe_table(df: pd.DataFrame, numeric_cols: Optional[List[str]] = None, ppm_cols: Optional[List[str]] = None, pct_cols: Optional[List[str]] = None, bar_col: Optional[str] = None, max_rows: int = 12) -> None:
    if df.empty:
        st.markdown('<div class="note">No data available for the selected filters.</div>', unsafe_allow_html=True)
        return
    numeric_cols = numeric_cols or []
    ppm_cols = ppm_cols or []
    pct_cols = pct_cols or []
    display = df.head(max_rows).copy()
    max_bar = display[bar_col].max() if bar_col and bar_col in display.columns and not display.empty else 0
    html = ['<div class="table-panel"><table class="data-table">']
    html.append('<thead><tr>')
    for col in display.columns:
        html.append(f'<th class="{"num" if col in numeric_cols + ppm_cols + pct_cols else ""}">{col}</th>')
    html.append('</tr></thead><tbody>')
    for _, row in display.iterrows():
        html.append('<tr>')
        for col in display.columns:
            val = row[col]
            cls = "num" if col in numeric_cols + ppm_cols + pct_cols else ""
            if col in ppm_cols:
                try:
                    fval = float(val)
                    color_cls = "pill-red" if fval >= 50000 else "pill-yellow" if fval >= 30000 else "pill-green"
                    cell = f'<span class="{color_cls}">{fmt_ppm(val)}</span>'
                except Exception:
                    cell = "-"
            elif col in pct_cols:
                try:
                    fval = float(val)
                    color_cls = "pill-red" if fval >= 5 else "pill-yellow" if fval >= 3 else "pill-green"
                    cell = f'<span class="{color_cls}">{fmt_pct(val)}</span>'
                except Exception:
                    cell = "-"
            elif bar_col and col == bar_col:
                width = 0 if not max_bar else max(2, min(100, float(val) / max_bar * 100))
                cell = f'<div class="bar-cell"><span>{fmt_pct(val, 1)}</span><div class="mini-bar-bg"><div class="mini-bar" style="width:{width:.0f}%; background:{THEME["red"]};"></div></div></div>'
            elif col in numeric_cols:
                cell = fmt_int(val)
            else:
                cell = str(val)
            html.append(f'<td class="{cls}">{cell}</td>')
        html.append('</tr>')
    html.append('</tbody></table></div>')
    st.markdown("".join(html), unsafe_allow_html=True)


def download_excel_bytes(monthly: pd.DataFrame, model_summary: pd.DataFrame, line_summary: pd.DataFrame, phenomena: pd.DataFrame, mando_monthly: Optional[pd.DataFrame] = None, mando_model: Optional[pd.DataFrame] = None, mando_phenomena: Optional[pd.DataFrame] = None) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        monthly.to_excel(writer, sheet_name="Monthly", index=False)
        model_summary.to_excel(writer, sheet_name="Model", index=False)
        line_summary.to_excel(writer, sheet_name="Line", index=False)
        phenomena.to_excel(writer, sheet_name="Defect Pareto", index=False)
        if mando_monthly is not None:
            mando_monthly.to_excel(writer, sheet_name="ManDo Monthly", index=False)
        if mando_model is not None:
            mando_model.to_excel(writer, sheet_name="ManDo Model", index=False)
        if mando_phenomena is not None:
            mando_phenomena.to_excel(writer, sheet_name="ManDo Defects", index=False)
    return output.getvalue()

# -----------------------------
# Session state
# -----------------------------
if "rules" not in st.session_state:
    st.session_state.rules = load_rules()
if "dataset" not in st.session_state:
    st.session_state.dataset = None
if "data_source_label" not in st.session_state:
    st.session_state.data_source_label = "Bundled sample data"

# Load sample data on first run
if st.session_state.dataset is None:
    sample_defects, sample_prod = load_sample_paths()
    if sample_defects and sample_prod:
        try:
            st.session_state.dataset = build_dataset(sample_defects[0], sample_prod, st.session_state.rules)
        except Exception as exc:
            st.session_state.dataset = None
            st.session_state.sample_error = str(exc)

# -----------------------------
# Sidebar navigation
# -----------------------------
with st.sidebar:
    st.markdown('<div class="sidebar-logo">JOVI</div><div class="sidebar-subtitle">QUALITY DASHBOARD</div><div class="sidebar-version-badge">APP VERSION ' + APP_VERSION + '</div>', unsafe_allow_html=True)
    page = st.radio(
        "Navigation",
        ["Overview", "ManDo Analysis", "Upload Data", "Rules", "Details", "About"],
        label_visibility="collapsed",
        captions=["Main dashboard", "Operator handling defects", "Update input files", "Calculation logic", "Raw summaries", "Version notes"],
    )
    st.markdown('<div class="sidebar-footer">Active filters update all charts dynamically.<br><br>Version: ' + APP_VERSION + '</div>', unsafe_allow_html=True)

# -----------------------------
# Upload Data page
# -----------------------------
if page == "Upload Data":
    st.markdown("# Upload Data")
    st.markdown("Upload one defects file and one or more monthly production files. The format must remain the same as the files used in the SKD Jan-Jun analysis.")

    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown("### Defects file")
        defects_file = st.file_uploader("Upload defects Excel file", type=["xlsx", "xls"], accept_multiple_files=False)
        st.markdown('<div class="note">Expected sheet: <b>QueryData</b>. Default date column: <b>TestTime</b>.</div>', unsafe_allow_html=True)
    with c2:
        st.markdown("### Production files")
        prod_files = st.file_uploader("Upload monthly production Excel files", type=["xlsx", "xls"], accept_multiple_files=True)
        st.markdown('<div class="note">Expected sheet: <b>ModelData</b>. Required columns: model, Input, BadMachine, BeginDate, EndDate.</div>', unsafe_allow_html=True)

    b1, b2 = st.columns([0.22, 0.78])
    with b1:
        process_clicked = st.button("Process uploaded data", use_container_width=True)
    with b2:
        sample_clicked = st.button("Reload bundled sample data", use_container_width=False)

    if process_clicked:
        if not defects_file or not prod_files:
            st.error("Please upload the defects file and at least one production file.")
        else:
            try:
                st.session_state.dataset = build_dataset(defects_file, prod_files, st.session_state.rules)
                st.session_state.data_source_label = "Uploaded files"
                st.success("Data processed successfully. Open the Overview page to see the updated dashboard.")
            except Exception as exc:
                st.error(f"Could not process uploaded data: {exc}")

    if sample_clicked:
        sample_defects, sample_prod = load_sample_paths()
        try:
            st.session_state.dataset = build_dataset(sample_defects[0], sample_prod, st.session_state.rules)
            st.session_state.data_source_label = "Bundled sample data"
            st.success("Bundled sample data reloaded successfully.")
        except Exception as exc:
            st.error(f"Could not reload sample data: {exc}")

    if st.session_state.dataset is not None:
        prod = st.session_state.dataset["production"]
        defects = st.session_state.dataset["defects"]
        kpis = overall_kpis(prod, defects)
        st.markdown("### Current loaded data")
        cols = st.columns(5)
        cols[0].metric("Produced", fmt_int(kpis["produced"]))
        cols[1].metric("Confirmed defects", fmt_int(kpis["confirmed"]))
        cols[2].metric("Confirmed PPM", fmt_ppm(kpis["ppm"]))
        cols[3].metric("Rejudge OK", fmt_int(kpis["rejudge"]))
        cols[4].metric("Records", fmt_int(kpis["records"]))

# -----------------------------
# Rules page
# -----------------------------
elif page == "Rules":
    st.markdown("# Rules")
    st.markdown("Rules are editable because what should or should not be considered may change over time.")

    rules = st.session_state.rules.copy()
    with st.form("rules_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            rules["date_column"] = st.text_input("Defect date column", rules.get("date_column", "TestTime"))
            rules["model_column"] = st.text_input("Model column", rules.get("model_column", "model"))
        with c2:
            rules["line_column"] = st.text_input("Line column", rules.get("line_column", "TestLine"))
            rules["phenomenon_column"] = st.text_input("Defect phenomenon column", rules.get("phenomenon_column", "Fault Phenomenon"))
        with c3:
            rules["rejudge_column"] = st.text_input("Rejudge column", rules.get("rejudge_column", "Maintenance"))
            rules["minimum_model_input_for_priority"] = st.number_input("Minimum model input for priority", min_value=0, value=int(rules.get("minimum_model_input_for_priority", 100)), step=10)

        st.markdown("### Rejudge OK / False NG logic")
        rejudge_text = st.text_area("Keywords considered Rejudge OK / False NG, one per line", "\n".join(rules.get("rejudge_keywords", [])), height=110)
        rules["rejudge_keywords"] = [x.strip() for x in rejudge_text.splitlines() if x.strip()]

        st.markdown("### ManDo classification logic")
        c4, c5 = st.columns([0.35, 0.65])
        with c4:
            rules["duty_type_column"] = st.text_input("Duty type column", rules.get("duty_type_column", "DutyType"))
        with c5:
            mando_text = st.text_area("Keywords considered ManDo, one per line", "\n".join(rules.get("mando_keywords", [])), height=110, help="The app normalizes spaces, hyphens and underscores, so Man Do, Man-do, Man_Do and Mando can be matched consistently.")
            rules["mando_keywords"] = [x.strip() for x in mando_text.splitlines() if x.strip()]

        st.markdown("### Optional exclusions")
        ex1, ex2, ex3 = st.columns(3)
        with ex1:
            ph_text = st.text_area("Exclude defect keywords", "\n".join(rules.get("exclude_phenomenon_keywords", [])), height=100)
        with ex2:
            model_text = st.text_area("Exclude model keywords", "\n".join(rules.get("exclude_model_keywords", [])), height=100)
        with ex3:
            line_text = st.text_area("Exclude line keywords", "\n".join(rules.get("exclude_line_keywords", [])), height=100)
        rules["exclude_phenomenon_keywords"] = [x.strip() for x in ph_text.splitlines() if x.strip()]
        rules["exclude_model_keywords"] = [x.strip() for x in model_text.splitlines() if x.strip()]
        rules["exclude_line_keywords"] = [x.strip() for x in line_text.splitlines() if x.strip()]
        rules["ignore_defects_outside_production_months"] = st.checkbox("Ignore defect records outside production file months", bool(rules.get("ignore_defects_outside_production_months", True)))

        saved = st.form_submit_button("Save rules locally")
        apply_only = st.form_submit_button("Apply rules to current session")

    if saved or apply_only:
        st.session_state.rules = rules
        if saved:
            save_rules(rules)
            st.success("Rules saved to config/rules.json.")
        else:
            st.success("Rules applied to current session.")
        st.info("To reprocess already loaded files with new rules, reload the sample data or process uploaded files again in the Upload Data page.")

    st.markdown("### Current rules JSON")
    st.code(json.dumps(st.session_state.rules, ensure_ascii=False, indent=2), language="json")

# -----------------------------
# ManDo Analysis page
# -----------------------------
elif page == "ManDo Analysis":
    st.markdown("# ManDo Analysis")
    st.markdown("Operator handling defects classified from the DutyType field. Variations such as ManDo, Mando, Man Do and Man-do are normalized by rule.")

    if st.session_state.dataset is None:
        st.error("No data loaded. Open the Upload Data page and load files.")
        st.stop()

    dataset = st.session_state.dataset
    all_prod = dataset["production"]
    all_defects = dataset["defects"]

    months = ["All"] + list(all_prod.sort_values("month_start")["month_label"].drop_duplicates())
    models = ["All"] + sorted([x for x in all_prod["model"].dropna().unique() if str(x).strip()])
    lines = ["All"] + sorted([x for x in all_defects["line"].dropna().unique() if str(x).strip()])

    f1, f2, f3, f4 = st.columns([0.8, 0.8, 0.8, 1.6])
    with f1:
        month_filter = st.selectbox("Month", months, index=0, key="mando_month")
    with f2:
        model_filter = st.selectbox("Model", models, index=0, key="mando_model")
    with f3:
        line_filter = st.selectbox("Line", lines, index=0, key="mando_line")
    with f4:
        st.markdown(f'<div class="last-update">ManDo keywords<br><b>{", ".join(st.session_state.rules.get("mando_keywords", []))}</b><br>Source: {st.session_state.data_source_label}<br><b>Version: {APP_VERSION}</b></div>', unsafe_allow_html=True)

    prod, defects = apply_dashboard_filters(dataset, month_filter, model_filter, line_filter, "All")
    monthly = summarize_mando_monthly(prod, defects)
    model = summarize_mando_model(prod, defects)
    phenomena = summarize_mando_phenomena(defects, top_n=10)
    line = summarize_mando_line(defects)

    produced = prod["Input"].sum() if not prod.empty else 0
    confirmed = int(defects["is_confirmed"].sum()) if not defects.empty else 0
    mando_count = int((defects["is_confirmed"] & defects["is_mando"]).sum()) if not defects.empty else 0
    mando_ppm = safe_div(mando_count, produced) * 1_000_000
    mando_share = safe_div(mando_count, confirmed) * 100
    min_input = int(st.session_state.rules.get("minimum_model_input_for_priority", 100))
    model_priority = model[model["produced"] >= min_input].copy()
    worst_model = model_priority.sort_values("mando_ppm", ascending=False).head(1)
    worst_month = monthly.sort_values("mando_ppm", ascending=False).head(1)

    k = st.columns(5)
    k[0].markdown(kpi_card("ManDo defects", fmt_int(mando_count), "Confirmed ManDo", "⚠", THEME["orange"]), unsafe_allow_html=True)
    k[1].markdown(kpi_card("ManDo PPM", fmt_ppm(mando_ppm), "Per produced units", "⌁", THEME["yellow"]), unsafe_allow_html=True)
    k[2].markdown(kpi_card("ManDo share", fmt_pct(mando_share, 1), "Of confirmed defects", "%", THEME["purple"]), unsafe_allow_html=True)
    k[3].markdown(kpi_card("Worst month", worst_month.iloc[0]["month_label"] if not worst_month.empty else "-", fmt_ppm(worst_month.iloc[0]["mando_ppm"]) + " PPM" if not worst_month.empty else "-", "▴", THEME["red"]), unsafe_allow_html=True)
    k[4].markdown(kpi_card("Worst model", worst_model.iloc[0]["model"] if not worst_model.empty else "-", fmt_ppm(worst_model.iloc[0]["mando_ppm"]) + " PPM" if not worst_model.empty else f"Min input: {min_input}", "▣", THEME["blue"]), unsafe_allow_html=True)

    r1 = st.columns([1.35, 1.0])
    with r1[0]:
        panel_start("ManDo defects and PPM by month")
        st.plotly_chart(chart_mando_monthly(monthly), use_container_width=True, config={"displayModeBar": False})
        panel_end()
    with r1[1]:
        panel_start("ManDo share of confirmed defects")
        st.plotly_chart(chart_mando_share(monthly), use_container_width=True, config={"displayModeBar": False})
        panel_end()

    r2 = st.columns([1.1, 1.1])
    with r2[0]:
        panel_start(f"Top models by ManDo PPM — min input {min_input}")
        st.plotly_chart(chart_mando_model(model, min_input=min_input, top_n=10), use_container_width=True, config={"displayModeBar": False})
        panel_end()
    with r2[1]:
        panel_start("Top ManDo defect phenomena")
        st.plotly_chart(chart_mando_phenomena(phenomena), use_container_width=True, config={"displayModeBar": False})
        panel_end()

    r3 = st.columns([1.2, 0.8])
    with r3[0]:
        panel_start("ManDo model ranking")
        table = model[model["produced"] > 0].sort_values(["mando_ppm", "mando_defects"], ascending=[False, False]).rename(columns={
            "model": "Model", "produced": "Produced", "confirmed_defects": "Confirmed", "mando_defects": "ManDo", "mando_ppm": "ManDo PPM", "mando_share": "ManDo Share"
        })
        render_dataframe_table(table[["Model", "Produced", "Confirmed", "ManDo", "ManDo PPM", "ManDo Share"]], numeric_cols=["Produced", "Confirmed", "ManDo"], ppm_cols=["ManDo PPM"], pct_cols=["ManDo Share"], max_rows=12)
        panel_end()
    with r3[1]:
        panel_start("ManDo by line")
        table = line.rename(columns={"line": "Line", "mando_defects": "ManDo", "share": "Share"})
        render_dataframe_table(table[["Line", "ManDo", "Share"]] if not table.empty else table, numeric_cols=["ManDo"], bar_col="Share", max_rows=8)
        st.markdown('<div class="small-muted">* Line view shows concentration only. PPM by line requires production input by line.</div>', unsafe_allow_html=True)
        panel_end()

# -----------------------------
# Details page
# -----------------------------
elif page == "Details":
    st.markdown("# Details")
    if st.session_state.dataset is None:
        st.error("No data loaded.")
    else:
        prod = st.session_state.dataset["production"]
        defects = st.session_state.dataset["defects"]
        monthly = summarize_monthly(prod, defects)
        model_summary = summarize_model(prod, defects)
        line_summary = summarize_line(defects)
        phenomena = summarize_phenomena(defects, top_n=20)
        mando_monthly = summarize_mando_monthly(prod, defects)
        mando_model = summarize_mando_model(prod, defects)
        mando_phenomena = summarize_mando_phenomena(defects, top_n=20)

        st.download_button(
            "Export summary report",
            data=download_excel_bytes(monthly, model_summary, line_summary, phenomena, mando_monthly, mando_model, mando_phenomena),
            file_name="skd_quality_dashboard_summary.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.markdown("### Monthly summary")
        st.dataframe(monthly, use_container_width=True, hide_index=True)
        st.markdown("### Model summary")
        st.dataframe(model_summary, use_container_width=True, hide_index=True)
        st.markdown("### Line summary")
        st.dataframe(line_summary, use_container_width=True, hide_index=True)
        st.markdown("### Confirmed defect Pareto")
        st.dataframe(phenomena, use_container_width=True, hide_index=True)
        st.markdown("### ManDo monthly summary")
        st.dataframe(mando_monthly, use_container_width=True, hide_index=True)
        st.markdown("### ManDo model summary")
        st.dataframe(mando_model, use_container_width=True, hide_index=True)
        st.markdown("### ManDo defect Pareto")
        st.dataframe(mando_phenomena, use_container_width=True, hide_index=True)

# -----------------------------
# About page
# -----------------------------
elif page == "About":
    st.markdown("# About")
    st.markdown(f"""
    **{APP_TITLE}**  
    Version: **{APP_VERSION}**

    This dashboard analyzes SKD production and defect data using the same input format validated in the Jan-Jun/2026 dataset.

    ### Current scope
    - Upload one defects file and multiple monthly production files.
    - Calculate produced units, confirmed defects, Rejudge OK / False NG, Straight Rate, and confirmed PPM.
    - Show monthly trend, model ranking, line concentration, confirmed defect Pareto, and daily trend.
    - Dedicated ManDo analysis page with monthly trend, PPM by model, ManDo share, and ManDo defect Pareto.
    - Edit rules for Rejudge OK, ManDo classification, and optional exclusions.

    ### Important note
    PPM by line is not calculated because the current production input files are by **model**, not by **line**. The line panel shows defect concentration only.
    """)
    st.markdown("### Version history")
    st.markdown("""
    - **v0.1.3** — Added visible version badge in the header and sidebar to confirm the running version.
    - **v0.1.2** — Fixed left navigation visibility and corrected chart/table panel layout so titles no longer create oversized empty boxes.
    - **v0.1.1** — Added dedicated ManDo Analysis page, flexible ManDo keyword rules, ManDo charts, ManDo tables, and ManDo export sheets.
    - **v0.1.0** — Initial dashboard with sample SKD Jan-Jun data, upload page, editable rules page, and dark 16:9-style visual layout.
    """)

# -----------------------------
# Overview page
# -----------------------------
else:
    if st.session_state.dataset is None:
        st.error("No data loaded. Open the Upload Data page and load files.")
        if hasattr(st.session_state, "sample_error"):
            st.code(st.session_state.sample_error)
        st.stop()

    dataset = st.session_state.dataset
    all_prod = dataset["production"]
    all_defects = dataset["defects"]

    # Filter options
    months = ["All"] + list(all_prod.sort_values("month_start")["month_label"].drop_duplicates())
    models = ["All"] + sorted([x for x in all_prod["model"].dropna().unique() if str(x).strip()])
    lines = ["All"] + sorted([x for x in all_defects["line"].dropna().unique() if str(x).strip()])
    defects_list = ["All"] + sorted([x for x in all_defects["phenomenon"].dropna().unique() if str(x).strip()])

    min_date = all_prod["BeginDate"].min()
    max_date = all_prod["EndDate"].max() - pd.Timedelta(days=1) if all_prod["EndDate"].notna().any() else all_defects["date"].max()
    last_update = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")

    top = st.columns([1.35, 0.56, 0.56, 0.56, 0.56, 0.9])
    with top[0]:
        st.markdown(
            f"""
            <div class="title-block">
                <div class="main-title">QUALITY OVERVIEW</div>
                <div class="sub-title">SKD Defects Analysis Dashboard</div>
                <div class="version-badge">APP VERSION {APP_VERSION}</div>
                <div class="period">Data period: {min_date.strftime('%d/%m/%Y') if pd.notna(min_date) else '-'} – {max_date.strftime('%d/%m/%Y') if pd.notna(max_date) else '-'}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with top[1]:
        month_filter = st.selectbox("Month", months, index=0)
    with top[2]:
        model_filter = st.selectbox("Model", models, index=0)
    with top[3]:
        line_filter = st.selectbox("Line", lines, index=0)
    with top[4]:
        defect_filter = st.selectbox("Defect", defects_list, index=0)
    with top[5]:
        st.markdown(f'<div class="last-update">Last refresh<br><b>{last_update}</b><br>Source: {st.session_state.data_source_label}<br><b>Version: {APP_VERSION}</b></div>', unsafe_allow_html=True)

    prod, defects = apply_dashboard_filters(dataset, month_filter, model_filter, line_filter, defect_filter)
    kpis = overall_kpis(prod, defects)
    monthly = summarize_monthly(prod, defects)
    model_summary = summarize_model(prod, defects)
    line_summary = summarize_line(defects)
    phenomena = summarize_phenomena(defects, top_n=10)
    daily = summarize_daily(defects)

    # KPI cards
    c = st.columns(6)
    c[0].markdown(kpi_card("Produced (UN)", fmt_int(kpis["produced"]), "Total units", "▣", THEME["blue"]), unsafe_allow_html=True)
    c[1].markdown(kpi_card("Confirmed defects", fmt_int(kpis["confirmed"]), "Total defects", "✓", THEME["green"]), unsafe_allow_html=True)
    c[2].markdown(kpi_card("Confirmed PPM", fmt_ppm(kpis["ppm"]), "Parts per million", "⌁", THEME["purple"]), unsafe_allow_html=True)
    c[3].markdown(kpi_card("Straight rate", fmt_pct(kpis["straight_rate"]), "Input good rate", "◎", THEME["blue"]), unsafe_allow_html=True)
    c[4].markdown(kpi_card("Rejudge OK / False NG", fmt_int(kpis["rejudge"]), f"{fmt_pct(kpis['rejudge_rate'], 1)} of records", "●●", THEME["yellow"]), unsafe_allow_html=True)
    c[5].markdown(kpi_card("Total records", fmt_int(kpis["records"]), "Defect log records", "☷", THEME["orange"]), unsafe_allow_html=True)

    # First chart row
    r1 = st.columns([1.36, 1.2, 0.82])
    with r1[0]:
        panel_start("Produced x confirmed defects x PPM by month")
        st.plotly_chart(chart_monthly_combo(monthly), use_container_width=True, config={"displayModeBar": False})
        panel_end()
    with r1[1]:
        panel_start("Confirmed PPM by month")
        st.plotly_chart(chart_ppm_line(monthly), use_container_width=True, config={"displayModeBar": False})
        panel_end()
    with r1[2]:
        panel_start("Record status")
        st.plotly_chart(chart_status_donut(kpis), use_container_width=True, config={"displayModeBar": False})
        panel_end()

    # Second row tables
    r2 = st.columns([1.05, 1.0, 0.95])
    with r2[0]:
        panel_start("PPM by model")
        table = model_summary.copy()
        table = table[table["produced"] > 0].sort_values("confirmed_defects", ascending=False).head(8)
        table = table.rename(columns={"model": "Model", "produced": "Produced", "confirmed_defects": "Confirmed", "ppm": "PPM", "rate": "Rate"})
        total_row = pd.DataFrame([{"Model": "Total", "Produced": kpis["produced"], "Confirmed": kpis["confirmed"], "PPM": kpis["ppm"], "Rate": safe_div(kpis["confirmed"], kpis["produced"]) * 100}])
        table = pd.concat([table[["Model", "Produced", "Confirmed", "PPM", "Rate"]], total_row], ignore_index=True)
        render_dataframe_table(table, numeric_cols=["Produced", "Confirmed"], ppm_cols=["PPM"], pct_cols=["Rate"], max_rows=12)
        panel_end()
    with r2[1]:
        panel_start("Top 10 confirmed defects")
        table = phenomena.rename(columns={"phenomenon": "Defect", "qty": "Qty", "share": "Share"})
        render_dataframe_table(table[["Defect", "Qty", "Share"]], numeric_cols=["Qty"], pct_cols=[], bar_col="Share", max_rows=12)
        panel_end()
    with r2[2]:
        panel_start("PPM by line")
        table = line_summary.rename(columns={"line": "Line", "records": "Records", "confirmed_defects": "Confirmed", "share": "Part. %"})
        if not table.empty:
            table["PPM"] = "-"
            table = table[["Line", "Records", "Confirmed", "PPM", "Part. %"]]
        render_dataframe_table(table, numeric_cols=["Records", "Confirmed"], bar_col="Part. %", max_rows=8)
        st.markdown('<div class="small-muted">* PPM by line is not available because production input is not provided by line.</div>', unsafe_allow_html=True)
        panel_end()

    # Third row
    r3 = st.columns([1.25, 0.82, 1.0])
    with r3[0]:
        panel_start("Daily confirmed defects trend")
        st.plotly_chart(chart_daily(daily), use_container_width=True, config={"displayModeBar": False})
        panel_end()
    with r3[1]:
        panel_start("Rejudge OK / False NG rate by month")
        st.plotly_chart(chart_rejudge(monthly), use_container_width=True, config={"displayModeBar": False})
        panel_end()
    with r3[2]:
        panel_start("Monthly summary")
        summary = monthly.copy()
        summary = summary.rename(columns={
            "month_label": "Month",
            "produced": "Produced",
            "bad_machine": "Bad Machine",
            "straight_rate": "Straight Rate",
            "confirmed_defects": "Confirmed",
            "ppm_confirmed": "PPM",
        })
        summary = summary[["Month", "Produced", "Bad Machine", "Straight Rate", "Confirmed", "PPM"]]
        total = pd.DataFrame([{
            "Month": "Total",
            "Produced": kpis["produced"],
            "Bad Machine": kpis["bad_machine"],
            "Straight Rate": kpis["straight_rate"],
            "Confirmed": kpis["confirmed"],
            "PPM": kpis["ppm"],
        }])
        summary = pd.concat([summary, total], ignore_index=True)
        render_dataframe_table(summary, numeric_cols=["Produced", "Bad Machine", "Confirmed"], ppm_cols=["PPM"], pct_cols=["Straight Rate"], max_rows=10)
        st.markdown('<div class="small-muted">PPM = Confirmed defects / Produced × 1,000,000</div>', unsafe_allow_html=True)
        panel_end()

    st.markdown('<div class="footer-source">Source: SKD defect log and monthly production input files.</div>', unsafe_allow_html=True)
