
# AI Complexity Assessment (Nason Framework) – Enhanced

This version adds the 10 requested enhancements:

1. **Branding & Naming** – Editable brand name/colours, logo support, header bar.
2. **Preset templates** – One-click weights/thresholds for common functions.
3. **Edited dimensions** – Optional *Safety*, *Regulatory*, *Sensitivity*; two custom dimensions.
4. **Visuals & insights** – Plotly bar & bubble charts.
5. **PDF report** – Branded executive summary (logo included if uploaded).
6. **Governance & risk gates** – PII/Safety/Regulated flags influence recommendations.
7. **Evidence & notes** – Notes & Owner fields per task.
8. **Multi-project support** – Project switcher, JSON save/load.
9. **Solution pattern mapping** – Category → archetype, effort, risk.
10. **Azure/Enterprise-ready placeholders** – Simple access passcode; structure ready for Entra ID & DB later.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
- **Streamlit Community Cloud**: push these files to a public repo and deploy by selecting `app.py` as the entry point.
- **Azure App Service/Container Apps**: package as a container; expose port 8501; wire up Entra ID in front of the app (reverse proxy).

## Logo
Place your logo at `assets/logo.png` **or** upload it via the sidebar each session.
