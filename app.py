
import io, os, json, base64
from datetime import datetime
import pandas as pd
import numpy as np
import streamlit as st

# Optional libs
try:
    import plotly.express as px
except Exception:
    px = None

# ---- BRANDING & ACCESS ----
st.set_page_config(page_title="Complexity Assessment – Nason Framework", page_icon="🏗️", layout="wide")

# Sidebar branding controls
st.sidebar.subheader("Branding")
brand_name = st.sidebar.text_input("Consultancy name", value=st.session_state.get("brand_name", "ConstructAI Strategies"))
primary_color = st.sidebar.color_picker("Primary colour", st.session_state.get("primary_color", "#0B5FFF"))
accent_color = st.sidebar.color_picker("Accent colour", st.session_state.get("accent_color", "#FF6A00"))

# Logo handling: load from ./assets/logo.png if exists; else allow upload each session
if 'logo_bytes' not in st.session_state:
    # Try to load from repo path if shipped
    logo_path = os.path.join(os.getcwd(), 'assets', 'logo.png')
    if os.path.exists(logo_path):
        with open(logo_path, 'rb') as f:
            st.session_state['logo_bytes'] = f.read()

logo_file = st.sidebar.file_uploader("Upload logo (PNG/JPG)", type=["png","jpg","jpeg"], help="Optional: will be used in header and PDF report")
if logo_file is not None:
    st.session_state['logo_bytes'] = logo_file.read()

# Demo passcode (simple auth) – Azure/enterprise placeholder
st.sidebar.subheader("Access (demo)")
require_passcode = st.sidebar.toggle("Require access passcode", value=False)
passcode_value = st.sidebar.text_input("Set passcode", value=st.session_state.get("passcode_value", ""))

if require_passcode:
    entered = st.text_input("Enter access passcode to continue", type="password")
    if passcode_value and entered != passcode_value:
        st.warning("Enter the correct passcode to use the app.")
        st.stop()

# Save branding to session
st.session_state.update({"brand_name": brand_name, "primary_color": primary_color, "accent_color": accent_color, "passcode_value": passcode_value})

# Inject simple header style
st.markdown(f"""
<style>
.header-bar {{ background: linear-gradient(90deg, {primary_color}, {accent_color}); height: 6px; margin-bottom:8px; }}
.brand-title {{ font-size: 26px; font-weight: 700; margin: 0; }}
.brand-sub {{ color: #444; }}
.badge {{ padding: 2px 6px; border-radius: 6px; font-size: 11px; color: white; }}
.badge-simple {{ background-color: #2e7d32; }}
.badge-complicated {{ background-color: #f9a825; }}
.badge-complex {{ background-color: #c62828; }}
</style>
<div class="header-bar"></div>
""", unsafe_allow_html=True)

# Header with logo
cols = st.columns([1,8])
with cols[0]:
    if st.session_state.get('logo_bytes'):
        st.image(st.session_state['logo_bytes'], caption=None, use_column_width='always')
with cols[1]:
    st.markdown(f"<p class='brand-title'>{brand_name} – AI Complexity Assessment</p>", unsafe_allow_html=True)
    st.caption("Operationalising Rick Nason's Simple/Complicated/Complex lens for AI automation & augmentation.")

# ---- PRESETS ----
st.sidebar.subheader("Presets")
DEFAULT_DIMENSIONS = [
    {"key": "clarity", "label": "Clarity of Rules (1=unclear, 5=fully rule-based)"},
    {"key": "predictability", "label": "Predictability of Outcomes (1=highly variable, 5=highly predictable)"},
    {"key": "judgment", "label": "Human Judgment Required (1=minimal, 5=very high)"},
    {"key": "data", "label": "Data Availability/Quality (1=poor, 5=high)"},
    {"key": "impact", "label": "Impact of Errors (1=low, 5=critical)"},
]

OPTIONAL_DIMENSIONS = [
    {"key": "safety", "label": "Safety Criticality (1=none, 5=life/limb risk)"},
    {"key": "regulatory", "label": "Regulatory Exposure (1=none, 5=highly regulated)"},
    {"key": "sensitivity", "label": "Data Sensitivity (1=public, 5=confidential/PII)"},
]

PRESETS = {
    "Site Operations":       ({"clarity":1.0,"predictability":1.1,"judgment":1.3,"data":1.0,"impact":1.4}, {"simple_min":20,"complicated_min":15}),
    "Commercial/Finance":    ({"clarity":1.1,"predictability":1.2,"judgment":1.0,"data":1.2,"impact":1.3}, {"simple_min":21,"complicated_min":16}),
    "Design/Engineering":    ({"clarity":1.0,"predictability":1.0,"judgment":1.4,"data":1.0,"impact":1.2}, {"simple_min":20,"complicated_min":15}),
    "HSEQ":                  ({"clarity":1.0,"predictability":1.0,"judgment":1.2,"data":1.0,"impact":1.6}, {"simple_min":22,"complicated_min":17}),
    "PMO":                   ({"clarity":1.2,"predictability":1.2,"judgment":1.0,"data":1.2,"impact":1.2}, {"simple_min":20,"complicated_min":15}),
}

preset = st.sidebar.selectbox("Apply weighting preset", ["(none)"] + list(PRESETS.keys()))

# Weights and thresholds baseline
if 'weights' not in st.session_state:
    st.session_state['weights'] = {d['key']:1.0 for d in DEFAULT_DIMENSIONS}
if 'thresholds' not in st.session_state:
    st.session_state['thresholds'] = {"simple_min":20, "complicated_min":15}

if preset != "(none)":
    w,t = PRESETS[preset]
    st.session_state['weights'].update(w)
    st.session_state['thresholds'].update(t)

# ---- EDITED DIMENSIONS (configurable) ----
st.sidebar.subheader("Dimensions")
active_optional_keys = st.sidebar.multiselect("Include optional dimensions", [d['key'] for d in OPTIONAL_DIMENSIONS], default=[])

custom_dim1 = st.sidebar.text_input("Custom dimension 1 (optional)")
custom_dim2 = st.sidebar.text_input("Custom dimension 2 (optional)")

# Build active dimension list
active_dims = DEFAULT_DIMENSIONS + [d for d in OPTIONAL_DIMENSIONS if d['key'] in active_optional_keys]
if custom_dim1:
    active_dims.append({"key": custom_dim1.strip().lower().replace(' ','_'), "label": custom_dim1.strip() + " (1–5)"})
if custom_dim2:
    active_dims.append({"key": custom_dim2.strip().lower().replace(' ','_'), "label": custom_dim2.strip() + " (1–5)"})

# Ensure weights exist for all active dims
for d in active_dims:
    st.session_state['weights'].setdefault(d['key'], 1.0)

# Weight sliders
st.sidebar.markdown("**Weights**")
for d in active_dims:
    st.session_state['weights'][d['key']] = st.sidebar.slider(d['label'].split(' (')[0] + " weight", 0.0, 3.0, float(st.session_state['weights'][d['key']]), 0.1)

# Thresholds
st.sidebar.markdown("---")
st.sidebar.markdown("**Thresholds**")
st.session_state['thresholds']["simple_min"] = st.sidebar.slider("Simple: weighted score ≥", 5, 40, int(st.session_state['thresholds']["simple_min"]))
st.session_state['thresholds']["complicated_min"] = st.sidebar.slider("Complicated: weighted score ≥", 5, 35, int(st.session_state['thresholds']["complicated_min"]))

# ---- PROJECTS (multi-project support) ----
if 'projects' not in st.session_state:
    st.session_state['projects'] = {"Default": pd.DataFrame()}
if 'current_project' not in st.session_state:
    st.session_state['current_project'] = "Default"

st.sidebar.subheader("Projects")
proj_names = list(st.session_state['projects'].keys())
current = st.sidebar.selectbox("Current project", proj_names, index=proj_names.index(st.session_state['current_project']))
st.session_state['current_project'] = current

if st.sidebar.button("➕ New project"):
    name = f"Project {len(st.session_state['projects'])+1}"
    st.session_state['projects'][name] = pd.DataFrame()
    st.session_state['current_project'] = name

# Save/Load project
st.sidebar.markdown("**Save/Load**")
exp = st.sidebar.expander("Export/Import project data")
with exp:
    if st.button("Export project → JSON"):
        df = st.session_state['projects'][st.session_state['current_project']]
        payload = {
            "project": st.session_state['current_project'],
            "brand": {"name": brand_name, "primary": primary_color, "accent": accent_color},
            "weights": st.session_state['weights'],
            "thresholds": st.session_state['thresholds'],
            "dimensions": [d['key'] for d in active_dims],
            "data": df.to_dict(orient='records') if not df.empty else []
        }
        data = json.dumps(payload).encode('utf-8')
        st.download_button("Download JSON", data=data, file_name=f"{st.session_state['current_project']}.json", mime="application/json")

    up_json = st.file_uploader("Import JSON", type=["json"])
    if up_json is not None:
        try:
            payload = json.load(up_json)
            name = payload.get("project", f"Imported {datetime.now().strftime('%H%M%S')}")
            df = pd.DataFrame(payload.get("data", []))
            st.session_state['projects'][name] = df
            st.session_state['current_project'] = name
            # Restore basic settings (non-persistent across restarts only)
            st.session_state['weights'] = payload.get("weights", st.session_state['weights'])
            st.session_state['thresholds'] = payload.get("thresholds", st.session_state['thresholds'])
            st.success(f"Imported project '{name}'.")
        except Exception as e:
            st.error(f"Import failed: {e}")

# Utility: get current dataframe and ensure columns
ACTIVE_KEYS = [d['key'] for d in active_dims]
base_cols = ["Project","Function","Task"] + [k.capitalize() for k in ACTIVE_KEYS] + ["PII","SafetyCritical","Regulated","Notes","Owner"]

if st.session_state['projects'][st.session_state['current_project']].empty:
    st.session_state['projects'][st.session_state['current_project']] = pd.DataFrame(columns=base_cols)

# Ensure new columns exist if dimensions changed
for col in base_cols:
    if col not in st.session_state['projects'][st.session_state['current_project']].columns:
        st.session_state['projects'][st.session_state['current_project']][col] = []

# ---- ADD TASK (with governance & notes) ----
st.markdown("### ➕ Add a task")
cols = st.columns([1,1] + [1]*len(ACTIVE_KEYS) + [0.8,0.8,0.8,1.2,1])
function = cols[0].text_input("Function", placeholder="e.g., Procurement")
task = cols[1].text_input("Task", placeholder="e.g., Subcontractor pre-qualification")

values = {}
for i, key in enumerate(ACTIVE_KEYS):
    values[key] = cols[2+i].slider(key.capitalize(), 1, 5, 3)

pii = cols[2+len(ACTIVE_KEYS)].checkbox("PII")
safety_flag = cols[3+len(ACTIVE_KEYS)].checkbox("Safety-critical")
regulated = cols[4+len(ACTIVE_KEYS)].checkbox("Regulated")
notes = cols[5+len(ACTIVE_KEYS)].text_input("Notes")
owner = cols[6+len(ACTIVE_KEYS)].text_input("Owner", placeholder="e.g., Jane D")

if st.button("Add to table"):
    if function and task:
        row = {"Project": st.session_state['current_project'], "Function": function, "Task": task,
               **{k.capitalize(): values[k] for k in ACTIVE_KEYS},
               "PII": bool(pii), "SafetyCritical": bool(safety_flag), "Regulated": bool(regulated),
               "Notes": notes, "Owner": owner}
        df = st.session_state['projects'][st.session_state['current_project']]
        st.session_state['projects'][st.session_state['current_project']] = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
        st.success("Task added.")
    else:
        st.warning("Please enter both Function and Task.")

# ---- CLASSIFICATION & RECOMMENDATIONS ----
CATEGORY_COLORS = {"Simple":"#2e7d32", "Complicated":"#f9a825", "Complex":"#c62828"}

SOLUTION_PATTERNS = {
    "Simple": {
        "pattern": "Automate (RPA/scripts/SOP digitisation)",
        "effort": "Low–Medium",
        "risk": "Low",
        "notes": "Stable rules & outcomes."
    },
    "Complicated": {
        "pattern": "Augment + partial automation (GenAI copilot + RAG + approvals)",
        "effort": "Medium",
        "risk": "Medium",
        "notes": "Predictable with expertise; keep human-in-the-loop."
    },
    "Complex": {
        "pattern": "Augment for sense-making (experiments/simulations/workshops); agentic orchestration with guardrails",
        "effort": "Medium–High",
        "risk": "High",
        "notes": "Probe–sense–respond; prioritise learning."
    }
}

GOVERNANCE_RULES = "If PII or Safety-critical or Regulated → additional approvals required before automation."

# Helper: classify

def classify(row, weights, thresholds):
    clarity = int(row.get('Clarity',3))
    predict = int(row.get('Predictability',3))
    judgment = int(row.get('Judgment',3))
    # Weighted total across all active dims
    total = 0.0
    for k in ACTIVE_KEYS:
        total += float(row.get(k.capitalize(), 3)) * float(weights.get(k, 1.0))

    if predict >= 4 and clarity >= 4 and judgment <= 2:
        cat = "Simple"
    elif predict <= 2 or judgment >= 4:
        cat = "Complex"
    else:
        if total >= thresholds['simple_min']:
            cat = "Simple"
        elif total >= thresholds['complicated_min']:
            cat = "Complicated"
        else:
            cat = "Complex"

    return cat, round(total,2)

# Work dataframe
df = st.session_state['projects'][st.session_state['current_project']].copy()

if not df.empty:
    cats, scores, recs, patterns, efforts, risks = [], [], [], [], [], []
    for _, r in df.iterrows():
        cat, score = classify(r, st.session_state['weights'], st.session_state['thresholds'])
        cats.append(cat); scores.append(score)
        # Base recommendation
        if cat == 'Simple':
            rec = "Automate: rules/RPA/scripts; document SOPs."
        elif cat == 'Complicated':
            rec = "Augment: GenAI copilot + RAG; approvals; partial automation."
        else:
            rec = "Augment for sense-making: experiments, workshops; strong guardrails."
        # Governance gating
        if bool(r.get('PII')) or bool(r.get('SafetyCritical')) or bool(r.get('Regulated')):
            rec = "⚠️ Governance gate: additional approvals required. " + rec
        recs.append(rec)
        # Pattern mapping
        pat = SOLUTION_PATTERNS[cat]
        patterns.append(pat['pattern']); efforts.append(pat['effort']); risks.append(pat['risk'])

    df['Category'] = cats
    df['Weighted Score'] = scores
    df['Recommendation'] = recs
    df['Solution Pattern'] = patterns
    df['Effort'] = efforts
    df['Risk'] = risks

    st.markdown("### 📊 Results")
    st.dataframe(df, use_container_width=True)

    # ---- VISUALS & INSIGHTS ----
    st.markdown("### 📈 Visuals")
    if px is not None:
        c1, c2 = st.columns(2)
        cat_counts = df['Category'].value_counts().reset_index()
        cat_counts.columns = ['Category','Count']
        c1.plotly_chart(px.bar(cat_counts, x='Category', y='Count', color='Category',
                               color_discrete_map=CATEGORY_COLORS, title='Tasks by Category'), use_container_width=True)

        # Bubble chart: Impact vs Predictability sized by Judgment
        if all(col in df.columns for col in ['Impact','Predictability','Judgment']):
            c2.plotly_chart(px.scatter(df, x='Predictability', y='Impact', size='Judgment',
                                       color='Category', color_discrete_map=CATEGORY_COLORS,
                                       hover_data=['Function','Task','Weighted Score'],
                                       title='Impact vs Predictability (size=Judgment)'), use_container_width=True)
    else:
        st.info("Install plotly for charts.")

    # ---- EXPORTS ----
    st.markdown("### ⬇️ Export")
    st.download_button("Download CSV", df.to_csv(index=False).encode('utf-8'), "assessment_results.csv", "text/csv")

    # PDF report
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import cm
    from reportlab.lib.utils import ImageReader

    def build_pdf():
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        width, height = A4
        y = height - 2*cm
        # Header bar
        c.setFillColorRGB(0,0,0)
        c.rect(0, height-0.4*cm, width, 0.4*cm, fill=1, stroke=0)
        # Brand title
        c.setFont("Helvetica-Bold", 14)
        c.drawString(2*cm, y, f"{brand_name} – AI Complexity Assessment Report")
        y -= 0.8*cm
        c.setFont("Helvetica", 10)
        c.drawString(2*cm, y, f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}  |  Project: {st.session_state['current_project']}")
        # Logo
        if st.session_state.get('logo_bytes'):
            try:
                c.drawImage(ImageReader(io.BytesIO(st.session_state['logo_bytes'])), width-4*cm, height-3*cm, 3*cm, 3*cm, preserveAspectRatio=True, mask='auto')
            except Exception:
                pass
        y -= 1.2*cm
        # Summary
        counts = df['Category'].value_counts()
        c.setFont("Helvetica-Bold", 12); c.drawString(2*cm, y, "Summary"); y -= 0.5*cm
        c.setFont("Helvetica", 10)
        for k in ["Simple","Complicated","Complex"]:
            c.drawString(2.4*cm, y, f"{k}: {int(counts.get(k,0))}"); y -= 0.4*cm
        y -= 0.2*cm
        c.setFont("Helvetica-Bold", 12); c.drawString(2*cm, y, "Top opportunities"); y -= 0.5*cm
        c.setFont("Helvetica", 10)
        top = df.sort_values(["Category","Weighted Score"], ascending=[True, False]).head(12)
        for _, r in top.iterrows():
            line = f"- {r['Function']} :: {r['Task']} | {r['Category']} | score {r['Weighted Score']} | {r['Solution Pattern']}"
            c.drawString(2.4*cm, y, line[:110])
            y -= 0.4*cm
            if y < 3*cm:
                c.showPage(); y = height - 2*cm
        # Governance note
        y -= 0.3*cm
        c.setFont("Helvetica-Oblique", 9)
        c.drawString(2*cm, y, f"Governance: {GOVERNANCE_RULES}")
        c.showPage(); c.save()
        buf.seek(0)
        return buf.getvalue()

    if st.button("Generate PDF report"):
        pdf_bytes = build_pdf()
        st.download_button("Download PDF", data=pdf_bytes, file_name="assessment_report.pdf", mime="application/pdf")

else:
    st.info("Add tasks above or import a project JSON to begin.")

# ---- IMPORT CSV (legacy) ----
st.markdown("### 📥 Import from CSV (optional)")
up_csv = st.file_uploader("Upload CSV: Function, Task + active dimension columns", type=['csv'])
if up_csv is not None:
    try:
        temp = pd.read_csv(up_csv)
        # Coerce missing active columns
        for k in ACTIVE_KEYS:
            col = k.capitalize()
            if col not in temp.columns:
                temp[col] = 3
        # Governance cols
        for c in ["PII","SafetyCritical","Regulated","Notes","Owner"]:
            if c not in temp.columns:
                temp[c] = '' if c in ['Notes','Owner'] else False
        temp['Project'] = st.session_state['current_project']
        st.session_state['projects'][st.session_state['current_project']] = pd.concat(
            [st.session_state['projects'][st.session_state['current_project']], temp[base_cols]], ignore_index=True)
        st.success("CSV rows appended.")
    except Exception as e:
        st.error(f"CSV import failed: {e}")

st.markdown("---")
st.markdown("""
**Guide**
- **Simple** → automate (rules/RPA/scripts; SOPs)
- **Complicated** → augment + partial automation (GenAI copilot, RAG, approvals)
- **Complex** → augment for sense-making (experiments, simulations); agentic orchestration with guardrails

**Governance gates**: PII / Safety-critical / Regulated → approvals required before automation.

*This tool supports discovery & prioritisation and does not replace expert review or formal governance.*
""")
