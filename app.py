import streamlit as st
import spacy
import re
import plotly.graph_objects as go

from analyzers.clarity import check_clarity
from analyzers.metrics import check_metrics
from analyzers.risks import check_risks
from analyzers.claims import check_claims
from analyzers.tone import improve_tone

# ✅ PDF IMPORTS
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors


# -----------------------------
# ✅ BACKGROUND FUNCTION (ADDED)
# -----------------------------
def set_bg(image_file):
    import base64
    with open(image_file, "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    page_bg_img = f"""
    <style>
    .stApp {{
        background-image: url("data:image/jpg;base64,{encoded}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
    }}

    .stApp::before {{
        content: "";
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-color: rgba(0,0,0,0.6);
        z-index: -1;
    }}

    .glass {{
        background: rgba(255,255,255,0.08);
        padding: 20px;
        border-radius: 15px;
        backdrop-filter: blur(10px);
        margin-bottom: 20px;
    }}

    h1, h2, h3, h4 {{
        color: white;
    }}
    </style>
    """

    st.markdown(page_bg_img, unsafe_allow_html=True)


# -----------------------------
# ✅ COLOR FUNCTION
# -----------------------------
def get_color(score):
    if score >= 80:
        return "green"
    elif score >= 60:
        return "orange"
    else:
        return "red"


# -----------------------------
# ✅ PDF FUNCTION (UPDATED UI)
# -----------------------------
def generate_pdf_buffer(clarity_score, metric_values, risk_words, claim_words, overall_score, improved):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer)
    styles = getSampleStyleSheet()

    elements = []

    # TITLE
    elements.append(Paragraph(
        "<font size=18><b>Grant Proposal Analysis Report</b></font>",
        styles["Title"]
    ))
    elements.append(Spacer(1, 20))

    # CLARITY
    elements.append(Paragraph("<b>Clarity Score</b>", styles["Heading2"]))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph(f"{round(clarity_score,2)} / 100", styles["Normal"]))
    elements.append(Spacer(1, 15))

    # METRICS TABLE
    elements.append(Paragraph("<b>Metrics Detected</b>", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    if metric_values:
        data = [["#", "Value"]]
        for i, m in enumerate(set(metric_values), 1):
            data.append([i, m])

        table = Table(data, colWidths=[40, 200])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.darkblue),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("GRID", (0,0), (-1,-1), 1, colors.black),
        ]))

        elements.append(table)
    else:
        elements.append(Paragraph("No metrics found", styles["Normal"]))

    elements.append(Spacer(1, 15))

    # RISKS
    elements.append(Paragraph("<b>Risks Identified</b>", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    if risk_words:
        for r in set(risk_words):
            elements.append(Paragraph(f"• {r}", styles["Normal"]))
    else:
        elements.append(Paragraph("No risks mentioned", styles["Normal"]))

    elements.append(Spacer(1, 15))

    # CLAIMS
    elements.append(Paragraph("<b>Claims Analysis</b>", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    if claim_words:
        for c in set(claim_words):
            elements.append(Paragraph(f"• {c}", styles["Normal"]))
    else:
        elements.append(Paragraph("No unrealistic claims detected", styles["Normal"]))

    elements.append(Spacer(1, 15))

    # OVERALL SCORE
    elements.append(Paragraph("<b>Overall Score</b>", styles["Heading2"]))
    elements.append(Spacer(1, 8))
    elements.append(Paragraph(f"{overall_score} / 100", styles["Normal"]))

    elements.append(Spacer(1, 20))

    # IMPROVED PROPOSAL BOX
    elements.append(Paragraph("<b>Improved Proposal</b>", styles["Heading2"]))
    elements.append(Spacer(1, 10))

    box = Table([[Paragraph(improved, styles["Normal"])]], colWidths=[450])
    box.setStyle(TableStyle([
        ("BOX", (0,0), (-1,-1), 1, colors.blue),
        ("BACKGROUND", (0,0), (-1,-1), colors.whitesmoke),
        ("PADDING", (0,0), (-1,-1), 10),
    ]))

    elements.append(box)

    doc.build(elements)
    buffer.seek(0)

    return buffer


# -----------------------------
# APP START
# -----------------------------
nlp = spacy.load("en_core_web_sm")

st.set_page_config(page_title="Grant Proposal Improver", layout="wide")

set_bg("background.jpg")

st.title("📄 Grant Proposal Improver")
st.write("Paste your grant proposal below and get structured, human-friendly feedback.")

text = st.text_area("Paste your proposal here:", height=400)

if st.button("Analyze Proposal"):

    if text.strip() == "":
        st.warning("⚠ Please enter some proposal text first.")
    else:
        cleaned_text = text.strip()

        if len(cleaned_text.split()) > 1500:
            analysis_text = " ".join(cleaned_text.split()[:1500])
        else:
            analysis_text = cleaned_text

        clarity_score, clarity_msg = check_clarity(analysis_text)
        metrics_msg = check_metrics(cleaned_text)
        risk_msg = check_risks(cleaned_text)
        claim_msg = check_claims(cleaned_text)
        improved = improve_tone(cleaned_text)

        clarity_score = max(0, min(100, clarity_score))

        clarity_points = clarity_score

        if "no measurable metrics" in metrics_msg.lower():
            metrics_points = 40
        elif "some" in metrics_msg.lower():
            metrics_points = 70
        else:
            metrics_points = 100

        if "no risk analysis" in risk_msg.lower():
            risk_points = 40
        elif "limited" in risk_msg.lower():
            risk_points = 70
        else:
            risk_points = 100

        if "unrealistic" in claim_msg.lower():
            claim_points = 40
        elif "somewhat" in claim_msg.lower():
            claim_points = 70
        else:
            claim_points = 100

        overall_score = round(
            (clarity_points + metrics_points + risk_points + claim_points) / 4
        )

        doc = nlp(cleaned_text)

        metric_values = []
        risk_words = []
        claim_words = []

        for sent in doc.sents:
            s = sent.text.lower()

            numbers = re.findall(r"\$?\d+[\d,]*%?", sent.text)
            metric_values.extend(numbers)

            for word in ["risk", "challenge", "problem", "issue"]:
                if word in s:
                    risk_words.append(word)

            for word in ["guarantee", "ensure", "always", "100%"]:
                if word in s:
                    claim_words.append(word)

        st.markdown('<div class="glass">', unsafe_allow_html=True)

        st.subheader("📊 Dashboard Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric("Metrics Count", len(set(metric_values)))
        col2.metric("Risks Found", len(risk_words))
        col3.metric("Claims Found", len(claim_words))

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="glass">', unsafe_allow_html=True)

        st.subheader("📊 Visual Analysis")
        labels = ["Metrics", "Risks", "Claims"]
        values = [len(set(metric_values)), len(risk_words), len(claim_words)]

        col1, col2 = st.columns(2)

        with col1:
            bar_fig = go.Figure()
            bar_fig.add_trace(go.Bar(x=labels, y=values, text=values, textposition='auto'))
            bar_fig.update_layout(title="bar chart analysis ", height=400, template="plotly_dark")
            st.plotly_chart(bar_fig, use_container_width=True)

        with col2:
            pie_fig = go.Figure()
            pie_fig.add_trace(go.Pie(labels=labels, values=values, hole=0.3))
            pie_fig.update_layout(title="Pie Chart Distribution", height=400, template="plotly_dark")
            st.plotly_chart(pie_fig, use_container_width=True)

        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="glass">', unsafe_allow_html=True)

        st.subheader("📊 Analysis Report")

        total = sum(values) if sum(values) != 0 else 1

        metrics_percent = round((values[0] / total) * 100, 2)
        risks_percent = round((values[1] / total) * 100, 2)
        claims_percent = round((values[2] / total) * 100, 2)

        st.markdown("### 📖 Clarity Score")
        st.write(f"**{round(clarity_score,2)} / 100**")
        st.write("👉", clarity_msg)

        st.markdown("### 📈 Metrics Coverage")
        st.write(f" Percentage: {metrics_percent}%")
        st.write(f" {len(set(metric_values))} metrics found")

        if metric_values:
            for m in set(metric_values):
                st.write(f"→ {m}")
        else:
            st.error("No metrics found ❌")

        st.markdown("### ⚠ Risk Handling")
        st.write(f" Percentage: {risks_percent}%")
        st.write(f" {len(risk_words)} risks found")

        if risk_words:
            for r in set(risk_words):
                st.write(f"→ {r}")
        else:
            st.error("No risks mentioned ❌")

        st.markdown("### 🎯 Claim Realism")
        st.write(f" Percentage: {claims_percent}%")
        st.write(f" {len(claim_words)} claims found")

        if claim_words:
            for c in set(claim_words):
                st.write(f"→ {c}")
        else:
            st.success("Realistic proposal ✅")

        st.markdown("---")

        st.subheader("🏆 Overall Proposal Score")
        st.write(f"{overall_score} / 100")

        st.markdown("---")

        st.subheader("✍ Improved Version")
        st.write(improved)

        st.markdown('</div>', unsafe_allow_html=True)

        st.session_state["pdf_data"] = (
            clarity_score,
            metric_values,
            risk_words,
            claim_words,
            overall_score,
            improved
        )


if "pdf_data" in st.session_state:
    clarity_score, metric_values, risk_words, claim_words, overall_score, improved = st.session_state["pdf_data"]

    pdf_buffer = generate_pdf_buffer(
        clarity_score,
        metric_values,
        risk_words,
        claim_words,
        overall_score,
        improved
    )

    st.download_button(
        label="📄 Download Report as PDF",
        data=pdf_buffer,
        file_name="proposal_report.pdf",
        mime="application/pdf"
    )