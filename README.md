# PRADAR Calculadora (Integrada a PRADAR V3)
Coloca tus artefactos en:
- PRADAR V3/models/{preproc.pkl, xgb_pradar.json, calib_isotonic.pkl, feature_names.json (opcional)}
- PRADAR V3/data/processed/price_recomendado.(csv|parquet)

Ejecuta:
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
