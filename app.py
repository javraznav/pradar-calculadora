
import os, io, datetime as dt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="PRADAR · Calculadora VR", page_icon="🏷️", layout="wide")

BRAND = "#0B5CCB"; GREEN="#10B981"; YELLOW="#F59E0B"
ALPHA_DS = 0.6  # amortigua el uplift según elasticidad
BASE_DIR = os.path.dirname(__file__)

# ================= CSS =================
_css = """
<style>
:root { --brand:VAR_BRAND; --green:VAR_GREEN; --yellow:VAR_YELLOW; }
.block-container { padding-top:0.6rem; padding-bottom:0.1rem; max-width:1260px; border-left:2px solid var(--brand); border-right:2px solid var(--brand); }

/* Header */
.header-wrap { display:flex; align-items:center; gap:10px; margin:0 0 8px 0; }
.header-bullets { font-size:14px; line-height:1.22; color:#334155; padding-top:0px; margin-left:-8px; max-width:900px;  margin-top:22px; }
.header-bullets ul { margin:0; padding-left:14px; list-style:none; }
.header-bullets li { margin-bottom:4px; white-space:normal; overflow:visible; text-overflow:clip; line-height:1.28; }
/* black dots */

/* Cards & inputs */
.card { border:1px solid #e5e7eb; border-radius:12px; padding:8px; background:#fff; box-shadow:0 1px 3px rgba(0,0,0,.05); }
.inputs-grid { display:grid; grid-template-columns: 1fr 1fr; gap:6px; }
[data-testid="stWidgetLabel"] p { margin-bottom:2px !important; font-weight:600; color:#334155; }
div.stSelectbox, div.stNumberInput { margin-bottom:2px; }

/* Scenarios */
.sc-card { border:2px solid; border-radius:12px; padding:6px; text-align:center; background:#fff; min-height:78px; }
.sc-label { font-size:12px; font-weight:800; }
.sc-price { font-size:19px; font-weight:900; margin-top:0px; }
.sc-note { font-size:9px; color:#475569; margin-top:0px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.sc-btn { width:100%; border-radius:10px; padding:8px 10px; font-weight:800; border:2px solid; text-align:center; background:#fff; font-size:14px; }
.sc-btn.filled { color:#fff; }
.stButton > button:hover { background:#fff; border:2px solid var(--brand); color:var(--brand); font-weight:900; }
.stButton > button:focus, .stButton > button:active { outline:none; box-shadow:none !important; background:#fff; border:2px solid var(--brand); color:var(--brand); }

/* Calendar */
.calendar { width:100%; border-collapse:separate; border-spacing:4px; }
.calendar th { font-size:11px; font-weight:700; color:#64748b; }
.calendar td { width:14%; vertical-align:top; background:#f8fafc; border:1px solid #e5e7eb; border-radius:10px; padding:2px; height:46px; }
.calendar .day { font-size:11px; color:#334155; font-weight:700; }
.calendar .price { margin-top:4px; font-size:13px; font-weight:900; color:var(--brand); }
.calendar .inc { background:#f8fafc; border-color:#e5e7eb; }
.calendar .dec { background:#f8fafc; border-color:#e5e7eb; }
.calendar .today { outline:2px solid var(--brand); }

/* Actions (CSV + Copiar) */
.actions { display:flex; justify-content:flex-end; gap:10px; margin-top:2px; flex-wrap:nowrap; align-items:center; white-space:nowrap;  flex-wrap:nowrap; white-space:nowrap; gap:10px; }
.actions .btn { height:42px; border-radius:10px; font-weight:800; width:180px;  height:42px; min-width:180px; }
.actions .copy { background:var(--brand); color:#fff; border:none; }
[data-testid="stDownloadButton"] > div > button { height:42px; width:180px; border-radius:10px; background:var(--brand); color:#fff; font-weight:800; }
 .header-bullets li::before { content:'• '; margin-right:4px; color:#000; } 
 .sc-link{ display:block; text-decoration:none; color:inherit; } 
</style>
"""
st.markdown(_css.replace("VAR_BRAND", BRAND).replace("VAR_GREEN", GREEN).replace("VAR_YELLOW", YELLOW), unsafe_allow_html=True)

# ----- Header (espacio + logo nuevo a la izquierda + bullets a la derecha)
st.markdown('<div style="height:2px;"></div>', unsafe_allow_html=True)
cl_logo, cl_bul, _ = st.columns([1, 1.8, 0.2])
with cl_logo:
    logo_new = os.path.join(BASE_DIR, "images", "logo_pradar_main.png")
    fallback = os.path.join(BASE_DIR, "images", "logo.png")
    st.markdown('<div class="header-wrap">', unsafe_allow_html=True)
    if os.path.exists(logo_new):
        st.image(logo_new, width=230)
    elif os.path.exists(fallback):
        st.image(fallback, width=230)
    st.markdown('</div>', unsafe_allow_html=True)
with cl_bul:
    st.markdown(
        '<div class="header-bullets"><ul>'
        '<li>Elige perfil <strong>Conservador / Normal / Arriesgado</strong>: define el nivel de riesgo y la <strong>tarifa base</strong>.</li>'
        '<li>Completa los <strong>datos del anuncio</strong> (ciudad, tipo, habitaciones/baños, superhost, reserva instantánea, estancia mínima) para <strong>personalizar</strong> el cálculo.</li>'
        '<li>La <strong>tarjeta</strong> muestra la <strong>tarifa estándar (media anual)</strong> del perfil; el <strong>calendario</strong> reparte precios diarios alrededor de esa base.</li>'
        '<li>Navega mes a mes: precios con <strong>estacionalidad</strong> incorporada y ajuste <strong>automático multivariable</strong> (mercado, tipo, capacidad, superhost, lead time y señales de conversión).</li>'
        '<li><strong>Descarga el CSV</strong> con las tarifas del mes para usarlo donde necesites.</li>'
        '</ul></div>',
        unsafe_allow_html=True
    )

# =============== Integración con PRADAR V3 (artefactos reales) ===============
PRADAR_ROOT = os.getenv("PRADAR_ROOT") or (lambda cwd: (cwd.split("PRADAR V3")[0] + "PRADAR V3") if "PRADAR V3" in cwd else "/Users/javierrazmilic/Desktop/Pradar/PRADAR V3")(os.getcwd())
ARTIFACT_DIR = os.path.join(PRADAR_ROOT, "models")
DATA_PROCESSED = os.path.join(PRADAR_ROOT, "data", "processed")



@st.cache_resource(show_spinner=False)
def load_model_stack():
    # Lazy import to speed up first paint
    try:
        import numpy as _np
        import xgboost as _xgb
        import pickle as _pickle
    except Exception:
        return None
    preproc_p = os.path.join(ARTIFACT_DIR, "preproc.pkl")
    model_p   = os.path.join(ARTIFACT_DIR, "xgb_pradar.json")
    calib_p   = os.path.join(ARTIFACT_DIR, "calib_isotonic.pkl")
    feat_p    = os.path.join(ARTIFACT_DIR, "feature_names.json")
    try:
        preproc = _pickle.load(open(preproc_p, "rb")) if os.path.exists(preproc_p) else None
        model = None
        if os.path.exists(model_p):
            model = _xgb.XGBClassifier()
            model.load_model(model_p)
        calib = _pickle.load(open(calib_p, "rb")) if os.path.exists(calib_p) else None
        feat_names = None
        if os.path.exists(feat_p):
            import json; feat_names = json.load(open(feat_p, "r"))
        if model is None or preproc is None:
            return None
        return {"preproc": preproc, "model": model, "calib": calib, "feat_names": feat_names}
    except Exception:
        return None

    preproc_p = os.path.join(ARTIFACT_DIR, "preproc.pkl")
    model_p   = os.path.join(ARTIFACT_DIR, "xgb_pradar.json")
    calib_p   = os.path.join(ARTIFACT_DIR, "calib_isotonic.pkl")
    feat_p    = os.path.join(ARTIFACT_DIR, "feature_names.json")
    try:
        preproc = _pickle.load(open(preproc_p, "rb")) if os.path.exists(preproc_p) else None
        model = None
        if os.path.exists(model_p):
            model = _xgb.XGBClassifier()
            model.load_model(model_p)
        calib = _pickle.load(open(calib_p, "rb")) if os.path.exists(calib_p) else None
        feat_names = None
        if os.path.exists(feat_p):
            import json; feat_names = json.load(open(feat_p, "r"))
        if model is None or preproc is None:
            return None
        return {"preproc": preproc, "model": model, "calib": calib, "feat_names": feat_names}
    except Exception:
        return None


@st.cache_data(show_spinner=False)
def load_price_recommended():
    """
    Devuelve (df, meta) donde:
      - df: DataFrame con columnas: date, price_base?, price_optimal?, [city_col?], [listing_id?]
      - meta: {"city_col": str|None, "listing_level": bool}
    """
    import pandas as _pd
    cands = [
        os.path.join(DATA_PROCESSED, "price_recomendado.csv"),
        os.path.join(DATA_PROCESSED, "price_recomendado.parquet"),
        os.path.join(DATA_PROCESSED, "price_recomendado_mvp.csv"),
    ]
    for p in cands:
        if os.path.exists(p):
            try:
                if p.endswith(".parquet"):
                    df_raw = _pd.read_parquet(p)
                else:
                    df_raw = _pd.read_csv(p, parse_dates=["date"])
                # Detectar columnas clave
                city_col = _find_city_col_in_columns(df_raw.columns)
                has_listing = "listing_id" in df_raw.columns
                unique_listings = df_raw["listing_id"].nunique() if has_listing else 0
                listing_level = bool(has_listing and unique_listings == 1)
                # Seleccionar columnas útiles
                keep = [c for c in ["date","price_base","price_optimal","listing_id"] if c in df_raw.columns]
                if city_col: keep.append(city_col)
                df = df_raw[keep].copy()
                # Si hay ciudad y NO es nivel listing, agregamos por fecha+ciudad (mediana)
                if city_col and not listing_level:
                    agg = {}
                    if "price_base" in df.columns: agg["price_base"] = "median"
                    if "price_optimal" in df.columns: agg["price_optimal"] = "median"
                    grp = df.groupby(["date", city_col], as_index=False).agg(agg) if agg else df.drop_duplicates(["date", city_col])
                    df = grp
                else:
                    # Si no hay ciudad o es nivel listing, mantenemos tal cual (sin mezclar ciudades)
                    df = df.sort_values("date")
                meta = {"city_col": city_col, "listing_level": listing_level}
                return df, meta
            except Exception:
                continue
    return None, {"city_col": None, "listing_level": False}


def predict_listing_uplift_with_model(city_label, prop_type, bedrooms, bathrooms, superhost, min_n, max_n, instant):
    art = load_model_stack()
    if art is None: return 1.0
    preproc, model, calib = art["preproc"], art["model"], art["calib"]
    map_pt = {"Apartamento":"Entire home","Casa":"Entire home","Loft":"Entire home","Villa":"Entire villa","Habitación privada":"Private room in rental unit"}
    row = {
        "property_type": map_pt.get(prop_type, "Entire home"),
        "bedrooms": float(bedrooms),
        "bathrooms": float(bathrooms),
        "minimum_nights": int(min_n),
        "maximum_nights": int(max_n),
        "instant_bookable": 1 if instant=="Sí" else 0,
        "host_is_superhost": 1 if superhost=="Sí" else 0,
        "host_listings_count": 1, "geo_cluster": 0, "price_model": 0.0, "city": city_label,
    }
    try:
        cols = getattr(preproc, "feature_names_in_", None)
        import pandas as _pd
        if cols is None:
            X_raw = _pd.DataFrame([row])
        else:
            base = {c: ("" if c in ["property_type","city","geo_cluster"] else 0) for c in cols}
            for k,v in row.items():
                if k in base: base[k]=v
            X_raw = _pd.DataFrame([base], columns=cols)
        X_tr = preproc.transform(X_raw)
        proba = model.predict_proba(X_tr)[:,1]
        if calib is not None and hasattr(calib, "predict"):
            proba = calib.predict(proba)
        p = float(proba[0])
        uplift = 1.0 + (p - 0.5) * 0.20
        return float(max(0.90, min(1.10, uplift)))
    except Exception:
        return 1.0


def _find_city_col(df):
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in ['city','ciudad','municipio','town','market','area']:
        if cand in cols_lower:
            return cols_lower[cand]
    return None
# =============== Datos y helpers ===============
TOWNS = [
    "Palma de Mallorca","Calvià","Magaluf","Palmanova","Santa Ponsa","Portals Nous","Andratx","Peguera",
    "Sóller","Port de Sóller","Valldemossa","Deià","Pollença","Port de Pollença","Alcúdia","Port d'Alcúdia",
    "Playa de Muro","Can Picafort","Artà","Capdepera","Cala Ratjada","Canyamel","Cala Millor","Sa Coma",
    "Porto Cristo","Manacor","Felanitx","Santanyí","Cala d'Or","Portocolom","Campos","Ses Salines",
    "Colònia de Sant Jordi","Llucmajor","El Arenal","Algaida","Marratxí","Inca"
]

TOWNS_UI = ["Palma de Mallorca"] + sorted([t for t in TOWNS if t != "Palma de Mallorca"])
TOWN_MULT = {
    "Palma de Mallorca": 1.12, "Portals Nous": 1.18, "Valldemossa": 1.16, "Deià": 1.20,
    "Pollença": 1.10, "Port de Pollença": 1.12, "Alcúdia": 1.08, "Port d'Alcúdia": 1.10,
    "Cala d'Or": 1.06, "Santa Ponsa": 1.07, "Magaluf": 0.98, "El Arenal": 0.95,
    "Playa de Muro": 1.05, "Cala Millor": 1.03, "Sóller": 1.12, "Port de Sóller": 1.15
}
MESES_ES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]
def mes_es(dtdate: dt.date) -> str:
    return f"{MESES_ES[dtdate.month-1].capitalize()} {dtdate.year}"
def round_euro(x: float) -> int: return int(round(float(x)))
def simple_market_anchor(city_label: str, d: dt.date) -> float:
    base = 115.0; town_mult = TOWN_MULT.get(city_label, 1.00)
    weekend = 1.10 if d.weekday() in (4,5) else 1.0
    season = 1.0 + (d.month - 6) * 0.015
    return base * town_mult * weekend * season
def listing_factor(prop_type, bedrooms, bathrooms, superhost, min_n, max_n, instant):
    type_mult = {"Apartamento":1.00,"Casa":1.08,"Loft":0.97,"Villa":1.20,"Habitación privada":0.70}.get(prop_type,1.0)
    br_mult = 1.0 + max(-0.20, min(0.30, 0.04*(bedrooms-1)))
    ba_mult = 1.0 + max(-0.10, min(0.20, 0.03*(bathrooms-1)))
    sh_mult = 1.05 if superhost=="Sí" else 1.00
    ib_mult = 1.04 if instant=="Sí" else 1.00
    mn_mult = 1.0 - min(0.10, max(0.0, (min_n-2)*0.02))
    mx_mult = 1.0 + min(0.03, max(0.0, (max_n-30)/3000))
    return type_mult*br_mult*ba_mult*sh_mult*ib_mult*mn_mult*mx_mult



def market_anchor_via_pradar(d: dt.date, city_label: str):
    df, meta = load_price_recommended()
    city_col = meta.get("city_col")
    if df is None or "price_base" not in getattr(df, "columns", []):
        return None
    t = pd.Timestamp(d)
    try:
        if city_col:
            sub = df[df[city_col].astype(str).str.lower()==str(city_label).lower()]
            if sub.empty:
                sub = df  # fallback todas las ciudades
            # exacta o más cercana por fecha
            exact = sub[sub["date"]==t]
            if not exact.empty:
                val = float(exact.iloc[0]["price_base"])
            else:
                idx = (sub["date"]-t).abs().idxmin()
                val = float(sub.loc[idx, "price_base"])
        else:
            # Sin ciudad explícita: se toma base y se ajusta por multiplicador del pueblo
            exact = df[df["date"]==t]
            if not exact.empty:
                val = float(exact.iloc[0]["price_base"])
            else:
                idx = (df["date"]-t).abs().idxmin()
                val = float(df.loc[idx, "price_base"])
            val *= TOWN_MULT.get(city_label, 1.00)
        return val
    except Exception:
        return None


    t = pd.Timestamp(d)
    if t in df.index and not pd.isna(df.loc[t].get("price_base", None)):
        try: return float(df.loc[t, "price_base"])
        except Exception: pass
    try:
        idx = df.index.get_indexer([t], method="nearest")[0]
        val = df.iloc[idx]["price_base"]
        return float(val)
    except Exception:
        return None


def market_anchor(city_label: str, d: dt.date) -> float:
    v = market_anchor_via_pradar(d, city_label)
    if v is not None: return v
    return simple_market_anchor(city_label, d)





def optimize_price(base_price: float, scenario: str, d: dt.date, lf: float, city_label: str) -> float:
    df, meta = load_price_recommended()
    city_col = meta.get("city_col")
    listing_level = meta.get("listing_level", False)
    p_norm = None
    # Obtener price_optimal según ciudad (si hay) o global
    if df is not None and "price_optimal" in getattr(df, "columns", []):
        t = pd.Timestamp(d)
        use_df = df
        if city_col:
            sub = df[df[city_col].astype(str).str.lower()==str(city_label).lower()]
            if not sub.empty:
                use_df = sub
        try:
            exact = use_df[use_df["date"]==t]
            if not exact.empty:
                p_norm = float(exact.iloc[0]["price_optimal"])
            else:
                idx = (use_df["date"]-t).abs().idxmin()
                p_norm = float(use_df.loc[idx, "price_optimal"])
        except Exception:
            p_norm = None
    if p_norm is None:
        p_norm = base_price

    # Enfoque B si es nivel listing → no aplicamos uplift adicional
    if not listing_level:
        # Enfoque A: mercado → amortiguar uplift por elasticidad
        p_norm *= (float(lf) ** ALPHA_DS)

    # Perfiles
    if scenario == "Conservador":   p = p_norm * 0.98
    elif scenario == "Arriesgado":   p = p_norm * 1.03
    else:                            p = p_norm

    # Guardrails y redondeo
    p = max(25.0, min(p, 800.0))
    return round(p)




def scenario_factor(s): return 0.95 if s=="Conservador" else (1.05 if s=="Arriesgado" else 1.00)
def recommend(anchor, lf, sf): return round_euro(max(25.0, min(anchor*lf*sf, 800.0)))

def build_calendar(city, start, days, scen, prop_type, bedrooms, bathrooms, superhost, min_n, max_n, instant):
    # Listing uplift con modelo si está; si no, fallback simple
    try:
        lf = predict_listing_uplift_with_model(city, prop_type, bedrooms, bathrooms, superhost, min_n, max_n, instant)
        if lf == 1.0:
            lf = listing_factor(prop_type, bedrooms, bathrooms, superhost, min_n, max_n, instant)
    except Exception:
        lf = listing_factor(prop_type, bedrooms, bathrooms, superhost, min_n, max_n, instant)
    rows=[]
    for i in range(days):
        d = start + dt.timedelta(days=i)
        anchor = market_anchor(city, d)
        base = anchor * lf
        price = optimize_price(base, scen, d, lf, city)
        rows.append({"date": pd.Timestamp(d), "price": int(price)})
    df = pd.DataFrame(rows)
    df["date"]=pd.to_datetime(df["date"])
    return df


def render_month(df_selected, df_normal, month_start, scen_label):
    d_sel = df_selected.copy()
    d_sel["date"] = pd.to_datetime(d_sel["date"])
    d_norm = df_normal.copy()
    d_norm["date"] = pd.to_datetime(d_norm["date"])
    comp = pd.merge(d_sel, d_norm, on="date", how="left", suffixes=("_sel","_norm"))
    comp["diff"] = comp["price_sel"] - comp["price_norm"]
    comp_map = {r.date.date(): (int(r.price_sel), ("inc" if r.diff>0 else ("dec" if r.diff<0 else ""))) for r in comp.itertuples(index=False)}
    y, m = month_start.year, month_start.month
    first = dt.date(y, m, 1)
    start = first - dt.timedelta(days=first.weekday())
    last = dt.date(y, m, 28)
    while (last + dt.timedelta(days=1)).month == m:
        last += dt.timedelta(days=1)
    end = last + dt.timedelta(days=(6-last.weekday()))
    st.markdown(f"##### {mes_es(first)} · {scen_label}")
    headers = ''.join(f"<th>{d}</th>" for d in ["L","M","X","J","V","S","D"])
    html = f'<table class="calendar"><thead><tr>{headers}</tr></thead><tbody>'
    cur = start
    while cur <= end:
        html += "<tr>"
        for _ in range(7):
            if cur.month != m:
                html += '<td></td>'
            else:
                p, code_class = comp_map.get(cur, (None, ""))
                extra = f" {code_class}" if code_class else ""
                if p is None:
                    html += f'<td class="{extra.strip()}"><div class="day">{cur.day}</div></td>'
                else:
                    html += f'<td class="{extra.strip()}"><div class="day">{cur.day}</div><div class="price">€{p}</div></td>'
            cur += dt.timedelta(days=1)
        html += "</tr>"
    html += "</tbody></table>"
    st.markdown(html, unsafe_allow_html=True)

# Estado
if "scenario" not in st.session_state: st.session_state["scenario"] = "Normal"
# Leer perfil desde querystring (?scenario=Conservador/Normal/Arriesgado)
try:
    _qp = st.query_params
except Exception:
    try:
        _qp = st.experimental_get_query_params()
    except Exception:
        _qp = {}
_s = _qp.get("scenario")
if isinstance(_s, list) and _s:
    _s = _s[0]
if isinstance(_s, str) and _s in {"Conservador","Normal","Arriesgado"}:
    st.session_state["scenario"] = _s

start_date = dt.date.today(); HORIZON_DAYS = 365

# ----- Layout principal
left, right = st.columns([1,1])

with left:
    st.markdown('<div class="card"><div class="inputs-grid">', unsafe_allow_html=True)
    town = st.selectbox("Ciudad / Pueblo", TOWNS_UI, index=0)  # escribe para buscar
    prop_type = st.selectbox("Tipo", ["Apartamento","Casa","Loft","Villa","Habitación privada"], index=0)
    if prop_type == "Habitación privada":
        bedrooms = st.number_input("Habitaciones", min_value=1, max_value=1, value=1, step=1)
        raw_bath = st.number_input("Baños", min_value=1.0, max_value=1.0, value=1.0, step=0.5, format="%.1f")
    else:
        bedrooms = st.number_input("Habitaciones", min_value=0, max_value=10, value=2, step=1)
        raw_bath = st.number_input("Baños", min_value=0.0, max_value=10.0, value=1.0, step=0.5, format="%.1f")
    bathrooms = round(raw_bath * 2) / 2.0
    superhost = st.selectbox("Superhost", ["No","Sí"], index=0)
    instant = st.selectbox("Reserva instantánea", ["No","Sí"], index=1)
    min_nights = st.number_input("Estancia mínima", min_value=1, max_value=30, value=2, step=1)
    max_nights = st.number_input("Estancia máxima", min_value=7, max_value=365, value=90, step=1)
    st.markdown('</div></div>', unsafe_allow_html=True)


with right:
    
    
    
    # Precalcular 3 escenarios y su tarifa estándar (media 365d)
    df_norm = build_calendar(town, start_date, HORIZON_DAYS, "Normal", prop_type, bedrooms, bathrooms, superhost, min_nights, max_nights, instant)
    df_con  = build_calendar(town, start_date, HORIZON_DAYS, "Conservador", prop_type, bedrooms, bathrooms, superhost, min_nights, max_nights, instant)
    df_arr  = build_calendar(town, start_date, HORIZON_DAYS, "Arriesgado",  prop_type, bedrooms, bathrooms, superhost, min_nights, max_nights, instant)
    std_rates = { "Conservador": int(round(df_con["price"].mean())),
                  "Normal":      int(round(df_norm["price"].mean())),
                  "Arriesgado":  int(round(df_arr["price"].mean())) }
    c1, c2, c3 = st.columns(3)
    for idx, (label, color, note) in enumerate([
        ("Conservador", BRAND, "Ideal para maximizar ocupación."),
        ("Normal",     GREEN, "Equilibrio ocupación e ingreso."),
        ("Arriesgado", YELLOW,"Maximiza ingreso por noche.")
    ]):
        with [c1, c2, c3][idx]:
            selected = (st.session_state["scenario"] == label)
            if selected:
                st.markdown(f'<div class="sc-btn filled" style="border-color:{color}; background:{color}; color:#fff;">{label}</div>', unsafe_allow_html=True)
            else:
                if st.button(label, key=f"btn_{label}", use_container_width=True):
                    st.session_state["scenario"] = label
            price = std_rates[label]
            bg = "#fff" if not selected else "#eef4ff"
            st.markdown(f'<a class="sc-link" href="?scenario={label}"><div class="sc-card" style="border-color:{color}; background:{bg}">'
                        f'<div class="sc-label">{label}</div>'
                        f'<div class="sc-price">€{price}</div>'
                        f'<div class="sc-note">{note}</div>'
                        f'</div></a>', unsafe_allow_html=True)

    # Calendario (comparación SIEMPRE vs Normal)
    scen = st.session_state["scenario"]
    df_sel = {"Conservador": df_con, "Normal": df_norm, "Arriesgado": df_arr}[scen]

    # Navegación mensual
    start_month = dt.date(start_date.year, start_date.month, 1)
    end_date = start_date + dt.timedelta(days=HORIZON_DAYS-1)
    end_month = dt.date(end_date.year, end_date.month, 1)
    if "month_ptr" not in st.session_state: st.session_state["month_ptr"] = start_month
    m = st.session_state["month_ptr"]
    navL, navR = st.columns([1,1])
    with navL:
        if st.button("◀︎ Mes anterior", use_container_width=True):
            st.session_state["month_ptr"] = (m.replace(day=1) - dt.timedelta(days=1)).replace(day=1)
    with navR:
        if st.button("Mes siguiente ▶︎", use_container_width=True):
            st.session_state["month_ptr"] = (m.replace(day=28) + dt.timedelta(days=7)).replace(day=1)
    m = st.session_state["month_ptr"]
    if m < start_month: st.session_state["month_ptr"] = start_month; m = start_month
    if m > end_month:  st.session_state["month_ptr"] = end_month;  m = end_month

    render_month(df_sel, df_norm, m, scen)




    # Acciones: misma línea, mismo tamaño
    copy_text = "\\n".join(f"{r.date.strftime('%Y-%m-%d')},€{int(r.price)}" for r in df_sel.itertuples(index=False))
    csv = df_sel.assign(date=df_sel["date"].dt.strftime("%Y-%m-%d")).to_csv(index=False).encode("utf-8")
    st.markdown('<div class="actions">', unsafe_allow_html=True)
    st.download_button("Descargar CSV", data=csv, file_name="pradar_prices_mallorca.csv", mime="text/csv", key="csv_btn")
    st.markdown(f'<button class="btn copy" onclick="navigator.clipboard.writeText(`{copy_text}`)">Copiar precios</button>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
