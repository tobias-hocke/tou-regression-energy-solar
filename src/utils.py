import pandas as pd
import numpy as np
from pathlib import Path

def load_radiation(raw_dir: str) -> pd.DataFrame:
    """
    Loads and concatenates annual Globalstrahlung CSVs from Energy-Charts.
    Expected filenames to match: energy-charts_Globale_Solarstrahlung_in_Deutschland_im_Jahr_*.csv
    Returns a DataFrame with columns: ['datetime', 'global_radiation'] (radiation in W/m^2).
    """
    raw = Path(raw_dir)
    files = sorted(raw.glob("energy-charts_Globale_Solarstrahlung_in_Deutschland_im_Jahr_*.csv"))
    if not files:
        raise FileNotFoundError("No radiation CSVs found. Expected files matching 'energy-charts_Globale_Solarstrahlung_in_Deutschland_im_Jahr_*.csv'")
    frames = []
    for fp in files:
        df = pd.read_csv(fp)
        # Try common column names from Energy-Charts
        # Typical columns: ['Datum', 'Uhrzeit', 'W/m²'] or a combined timestamp column
        # Normalize to 'datetime' and 'global_radiation'
        cols = {c.lower(): c for c in df.columns}
        if 'datetime' in cols:
            # Already has a datetime column
            dt_col = cols['datetime']
            df['datetime'] = pd.to_datetime(df[dt_col], errors='coerce', utc=True).dt.tz_convert('Europe/Berlin')
        elif 'datum' in cols and ('uhrzeit' in cols or 'zeit' in cols):
            dcol = cols['datum']; tcol = cols.get('uhrzeit', cols.get('zeit'))
            df['datetime'] = pd.to_datetime(df[dcol].astype(str) + ' ' + df[tcol].astype(str), errors='coerce', dayfirst=True).dt.tz_localize('Europe/Berlin', nonexistent='shift_forward', ambiguous='NaT')
        else:
            # Fallback: try first column as timestamp
            first = df.columns[0]
            df['datetime'] = pd.to_datetime(df[first], errors='coerce').dt.tz_localize('Europe/Berlin', nonexistent='shift_forward', ambiguous='NaT')
        # Radiation column
        # Common labels: 'W/m²', 'Globalstrahlung', 'Global radiation', etc.
        rad_col = None
        for cand in df.columns:
            if str(cand).lower() in ['w/m²', 'w/m2', 'globalstrahlung', 'global radiation', 'ghi', 'global_horizontal_irradiance']:
                rad_col = cand
                break
        if rad_col is None:
            # Heuristic: numeric column aside from datetime
            num_cols = df.select_dtypes(include='number').columns.tolist()
            if num_cols:
                rad_col = num_cols[0]
            else:
                raise ValueError(f"Could not identify radiation column in {fp.name}")
        frames.append(df[['datetime', rad_col]].rename(columns={rad_col: 'global_radiation'}))
    out = pd.concat(frames, ignore_index=True).dropna(subset=['datetime']).sort_values('datetime')
    # Remove duplicates and ensure numeric
    out['global_radiation'] = pd.to_numeric(out['global_radiation'], errors='coerce')
    out = out.dropna(subset=['global_radiation']).reset_index(drop=True)
    return out

def load_generation(raw_dir: str) -> pd.DataFrame:
    """
    Loads and concatenates 'Öffentliche Nettostromerzeugung' CSVs.
    Returns DataFrame with at least: ['datetime', 'solar_generation'] (MWh).
    """
    raw = Path(raw_dir)
    files = sorted(raw.glob("energy-charts_Öffentliche_Nettostromerzeugung_in_Deutschland_*.csv"))
    if not files:
        files = sorted(raw.glob("energy-charts_Oeffentliche_Nettostromerzeugung_in_Deutschland_*.csv"))
    if not files:
        raise FileNotFoundError("No generation CSVs found. Expected files matching 'energy-charts_Öffentliche_Nettostromerzeugung_in_Deutschland_*.csv'")
    frames = []
    for fp in files:
        df = pd.read_csv(fp)
        # Normalize timestamp
        cols = {c.lower(): c for c in df.columns}
        if 'datetime' in cols:
            dt_col = cols['datetime']
            df['datetime'] = pd.to_datetime(df[dt_col], errors='coerce', utc=True).dt.tz_convert('Europe/Berlin')
        elif 'datum' in cols and ('uhrzeit' in cols or 'zeit' in cols):
            dcol = cols['datum']; tcol = cols.get('uhrzeit', cols.get('zeit'))
            df['datetime'] = pd.to_datetime(df[dcol].astype(str) + ' ' + df[tcol].astype(str), errors='coerce', dayfirst=True).dt.tz_localize('Europe/Berlin', nonexistent='shift_forward', ambiguous='NaT')
        else:
            first = df.columns[0]
            df['datetime'] = pd.to_datetime(df[first], errors='coerce').dt.tz_localize('Europe/Berlin', nonexistent='shift_forward', ambiguous='NaT')
        # Identify solar column (varies: 'Solar', 'Photovoltaik', etc.)
        solar_col = None
        for cand in df.columns:
            cl = str(cand).lower()
            if cl in ['solar', 'photovoltaik', 'pv', 'stromerzeugung_solar', 'solareinspeisung']:
                solar_col = cand; break
        if solar_col is None:
            # Heuristic: try columns containing 'solar' or 'pv'
            matches = [c for c in df.columns if ('solar' in str(c).lower() or 'photovolta' in str(c).lower() or 'pv' in str(c).lower())]
            if matches:
                solar_col = matches[0]
        if solar_col is None:
            raise ValueError(f"Could not find a solar generation column in {fp.name}")
        frames.append(df[['datetime', solar_col]].rename(columns={solar_col: 'solar_generation'}))
    out = pd.concat(frames, ignore_index=True).dropna(subset=['datetime']).sort_values('datetime')
    out['solar_generation'] = pd.to_numeric(out['solar_generation'], errors='coerce')
    out = out.dropna(subset=['solar_generation']).reset_index(drop=True)
    return out

def load_capacity(raw_dir: str) -> pd.DataFrame:
    """
    Loads 'Installierte_Netto-Leistung_zur_Stromerzeugung_in_Deutschland.csv'
    Returns hourly-aligned frame with ['datetime', 'capacity_solar_mw'] by forward-filling monthly/yearly values.
    """
    raw = Path(raw_dir)
    # Try multiple filename variants
    candidates = [
        "energy-charts_Installierte_Netto-Leistung_zur_Stromerzeugung_in_Deutschland.csv",
        "energy-charts_Installierte_Nettop_leistung_zur_Stromerzeugung_in_Deutschland.csv"
    ]
    file = None
    for c in candidates:
        fp = raw / c
        if fp.exists():
            file = fp; break
    if file is None:
        # fallback: any 'Installierte_Netto-Leistung' file
        matches = list(raw.glob("*Installierte_Netto-Leistung*.csv"))
        if matches:
            file = matches[0]
        else:
            raise FileNotFoundError("Installed capacity CSV not found.")
    df = pd.read_csv(file)
    # Expect some date column and a PV capacity column
    # Common date header: 'Datum', 'Monat', 'Jahr' — try to infer
    date_col = None
    for c in df.columns:
        if str(c).lower() in ['datum', 'date', 'monat', 'zeitpunkt', 'jahr', 'year']:
            date_col = c; break
    if date_col is None:
        date_col = df.columns[0]
    # Identify PV capacity column
    cap_col = None
    for cand in df.columns:
        cl = str(cand).lower()
        if 'solar' in cl or 'photovolta' in cl or cl in ['pv', 'installierte leistung photovoltaik', 'kapazität solar', 'kapazitaet solar']:
            cap_col = cand; break
    if cap_col is None:
        # heuristic: last numeric column
        numeric_cols = df.select_dtypes(include='number').columns.tolist()
        if numeric_cols:
            cap_col = numeric_cols[-1]
        else:
            raise ValueError("Could not identify PV capacity column.")
    # Build monthly or yearly series, then resample hourly by forward-fill
    series = pd.DataFrame({
        'date': pd.to_datetime(df[date_col], errors='coerce'),
        'capacity_solar_mw': pd.to_numeric(df[cap_col], errors='coerce')
    }).dropna()
    series = series.sort_values('date').set_index('date')
    # Create an hourly index spanning min..max with tz
    idx = pd.date_range(series.index.min(), series.index.max() + pd.Timedelta(days=1), freq='H', tz='Europe/Berlin')
    out = series.reindex(idx, method='ffill').reset_index().rename(columns={'index': 'datetime'})
    return out[['datetime', 'capacity_solar_mw']]
