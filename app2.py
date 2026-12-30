import streamlit as st
import re
import json
import io
import textwrap

# Safe import for Google Gemini SDK so app never crashes on load
try:
    from google import genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False

# Safe import for ReportLab PDF generation
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False


# ================= 1. JOB SCAM DETECTOR =================

def evaluate_heuristics(text, email):
    text_lower = text.lower()
    email_lower = email.lower().strip()
    words = text_lower.split()

    score = 0
    reasons = []

    has_generic_perks = any(
        p in text_lower for p in [
            "work from home", "flexible hours",
            "no experience required", "earn extra",
            "part time", "immediate joiner"
        ]
    )

    has_vague_role = any(
        r in text_lower for r in [
            "data entry", "form filling", "assistant",
            "typewriter", "virtual assistant", "online promoter"
        ]
    )

    if has_generic_perks and has_vague_role:
        score += 35
        reasons.append(
            "Generic role combined with no experience or flexible hours promises."
        )

    numbers = [int(n) for n in re.findall(r"\b\d+\b", text_lower)]

    if any(n >= 3000 for n in numbers) and any(
        p in text_lower for p in [
            "per day", "daily", "p/d", "per hour", "weekly payout"
        ]
    ):
        score += 35
        reasons.append(
            "Unusually high daily or short-term payment offered."
        )

    if any(
        c in text_lower for c in [
            "whatsapp", "telegram", "dm me", "contact on", "inbox"
        ]
    ):
        score += 25
        reasons.append(
            "Communication redirected to unofficial messaging channels."
        )

    if email_lower and any(
        domain in email_lower for domain in [
            "@gmail.com", "@yahoo.com",
            "@outlook.com", "@hotmail.com"
        ]
    ):
        score += 15
        reasons.append(
            "Recruiter uses a free public email domain."
        )

    if len(words) < 25:
        score += 20
        reasons.append(
            f"Description is brief ({len(words)} words)."
        )

    score = min(score, 100)

    verdict = (
        "HIGH RISK / LIKELY FRAUD" if score >= 50
        else "MODERATE RISK / CAUTION REQUIRED" if score >= 25
        else "LOW RISK / LIKELY SAFE"
    )

    return score, verdict, reasons or [
        "No high-risk scam indicators detected."
    ]


def evaluate_with_ai(text, email, api_key):
    if not GENAI_AVAILABLE:
        st.warning("google-genai package not installed. Using basic analysis.")
        return evaluate_heuristics(text, email)

    try:
        client = genai.Client(api_key=api_key)

        prompt = f"""
Analyze this job posting for recruitment fraud.

Job Posting:
{text}

Recruiter Email:
{email}

Return only JSON:
{{
"risk_score": 85,
"verdict": "HIGH RISK / LIKELY FRAUD",
"reasons": ["Reason 1", "Reason 2"]
}}
"""

        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )

        match = re.search(
            r"\{.*\}", response.text, re.DOTALL
        )

        if match:
            data = json.loads(match.group(0))
            score = max(0, min(100, int(data.get("risk_score", 50))))
            return (
                score,
                data.get("verdict", "MODERATE RISK"),
                data.get("reasons", ["Analyzed by AI."])
            )

        return evaluate_heuristics(text, email)

    except Exception:
        st.warning("AI scan unavailable. Using basic analysis.")
        return evaluate_heuristics(text, email)


# ================= 2. EMP SCAN (Converted from HTML/JS) =================

def run_emp_scan(job_text):
    job = job_text.lower()
    warnings = []
    advice = []
    score = 0

    # 1. Registration Fee Detection
    if re.search(r"registration fee|security deposit|processing fee|upfront payment|joining fee", job):
        warnings.append("A registration or payment demand was detected.")
        advice.append("Do not pay money to secure a job without independently verifying the employer.")
        score += 30

    # 2. Unrealistic Salary Detection
    if re.search(r"guaranteed job|guaranteed selection|earn.*per day|high salary.*no experience|easy money", job):
        warnings.append("Unrealistic salary or guaranteed selection promises were detected.")
        advice.append("Verify the salary and job conditions through official company sources.")
        score += 20

    # 3. Personal Information Detection
    if re.search(r"otp|bank password|cvv|credit card pin|net banking password", job):
        warnings.append("A request for confidential personal or banking information was detected.")
        advice.append("Never share OTPs, passwords or banking PINs with recruiters.")
        score += 30

    # 4. Urgency Detection
    if re.search(r"apply immediately|urgent hiring|limited slots|last chance|apply within 24 hours", job):
        warnings.append("Urgent application pressure was detected.")
        advice.append("Take time to verify the offer before responding.")
        score += 10

    # 5. Personal Email Detection
    if re.search(r"gmail\.com|yahoo\.com|outlook\.com", job):
        warnings.append("A personal email domain was detected.")
        advice.append("Check whether the recruiter can be contacted through the company's official website.")
        score += 10

    score = min(score, 100)

    if score >= 60:
        risk_level = "HIGH RISK"
    elif score >= 30:
        risk_level = "CAUTION - VERIFY OFFER"
    else:
        risk_level = "LOWER DETECTED RISK"

    if not advice:
        advice.append("Verify the employer independently before sharing personal information.")

    return score, risk_level, warnings, advice


# ================= 3. LINKEDIN PROFILE OPTIMIZER =================

def optimize_linkedin_profile(current_bio, target_role, api_key):
    if not api_key or not GENAI_AVAILABLE:
        return f"""
**Professional Headline:** Aspiring {target_role}

**About / Summary:**
{current_bio}

**Core Skills:**
- Problem Solving
- Teamwork
- Communication
- Data Analysis

*Enter a valid Gemini API key in the sidebar for AI enhancement.*
"""

    try:
        client = genai.Client(api_key=api_key)
        prompt = (
            f"Improve this LinkedIn bio for a candidate "
            f"aiming for {target_role}: {current_bio}"
        )
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt
        )
        return response.text

    except Exception as e:
        return f"Error generating profile: {str(e)}"


# ================= 4. RESUME BUILDER =================

def generate_resume_pdf(name, email, phone, education,
                        skills, achievements, projects,
                        hobbies, objective):
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    y = 800

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(200, y, "MY RESUME")
    y -= 50

    details = [
        ("Name", name),
        ("Email", email),
        ("Phone", phone),
        ("Education", education),
        ("Skills", skills),
        ("Achievements", achievements),
        ("Projects", projects),
        ("Hobbies", hobbies),
        ("Career Objective", objective)
    ]

    for title, value in details:
        if not value.strip():
            continue

        if y < 70:
            pdf.showPage()
            y = 800

        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(50, y, title + ":")
        y -= 20

        pdf.setFont("Helvetica", 11)
        lines = textwrap.wrap(value, 80)

        for line in lines:
            if y < 50:
                pdf.showPage()
                y = 800
                pdf.setFont("Helvetica", 11)
            pdf.drawString(50, y, line)
            y -= 18

        y -= 15

    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()


def generate_resume_text(name, email, phone, education,
                         skills, achievements, projects,
                         hobbies, objective):
    sections = [
        ("Name", name),
        ("Email", email),
        ("Phone", phone),
        ("Education", education),
        ("Skills", skills),
        ("Achievements", achievements),
        ("Projects", projects),
        ("Hobbies", hobbies),
        ("Career Objective", objective)
    ]
    out = ["MY RESUME", "=" * 40, ""]
    for title, val in sections:
        if val.strip():
            out.append(f"{title}:")
            out.append(val.strip())
            out.append("")
    return "\n".join(out)


# ================= MAIN STREAMLIT APPLICATION =================

st.set_page_config(
    page_title="InternScan AI",
    page_icon="🛡️",
    layout="centered"
)

st.title("🛡️ InternScan: Job Scam Detection & Career Hub")
st.write("Class 12 Corporate Security Simulation Project")
st.markdown("---")

# API Settings
st.sidebar.header("🔑 API Settings")
user_api_key = st.sidebar.text_input(
    "Enter Gemini API Key (Optional):",
    type="password"
)

# Creating four tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "🔍 Job Scam Detector",
    "🛡️ EMP Scan",
    "💼 LinkedIn Profile Optimizer",
    "📄 Resume Builder"
])


# ================= TAB 1: JOB SCAM DETECTOR =================

with tab1:
    st.subheader("🔍 Scan a Job Posting / Recruiter Details")

    text_input = st.text_area(
        "Paste the Job Description text here:",
        height=160,
        placeholder="Paste job posting or email content here...",
        key="tab1_text"
    )

    email_input = st.text_input(
        "Recruiter's Email Address (Optional):",
        placeholder="hr@company.com",
        key="tab1_email"
    )

    if st.button("🚀 Run Risk Analysis", key="tab1_btn"):
        if not text_input.strip():
            st.warning("Please paste some text content to analyze.")
        else:
            with st.spinner("Analyzing threat vectors..."):
                if user_api_key.strip():
                    score, verdict, reasons = evaluate_with_ai(
                        text_input, email_input, user_api_key.strip()
                    )
                else:
                    score, verdict, reasons = evaluate_heuristics(
                        text_input, email_input
                    )

            st.markdown("---")
            st.subheader("🎯 Scan Evaluation Report")
            st.write(f"**Aggregated Risk Index: {score}/100**")
            st.progress(score / 100)

            if score >= 50:
                st.error(f"🚨 Final Classification Verdict: {verdict}")
            elif score >= 25:
                st.warning(f"⚠️ Final Classification Verdict: {verdict}")
            else:
                st.success(f"✅ Final Classification Verdict: {verdict}")

            st.markdown("### 📋 Risk Factor Analysis Breakdown")
            for reason in reasons:
                if score >= 50:
                    st.error(reason)
                elif score >= 25:
                    st.warning(reason)
                else:
                    st.success(reason)


# ================= TAB 2: EMP SCAN =================

with tab2:
    st.subheader("🛡️ EMP SCAN - Employment Scam Scanner")
    st.write("Protect yourself from fake job and internship offers.")

    emp_job_text = st.text_area(
        "Paste the job offer or internship description below:",
        height=170,
        placeholder="Paste your job description here...",
        key="emp_job_text"
    )

    col1, col2 = st.columns([3, 1])
    with col1:
        scan_clicked = st.button("SCAN JOB OFFER", key="emp_scan_btn", use_container_width=True)
    with col2:
        clear_clicked = st.button("CLEAR", key="emp_clear_btn", use_container_width=True)

    if clear_clicked:
        st.rerun()

    if scan_clicked:
        if not emp_job_text.strip():
            st.warning("Please enter a job description first.")
        else:
            score, risk_level, warnings, advice = run_emp_scan(emp_job_text)

            st.markdown("---")
            st.subheader("Scan Results")
            st.metric("Risk Score", f"{score}/100")
            st.progress(score / 100)

            if score >= 60:
                st.error(f"**{risk_level}**")
            elif score >= 30:
                st.warning(f"**{risk_level}**")
            else:
                st.success(f"**{risk_level}**")

            st.markdown("### Detected Warning Signs")
            if not warnings:
                st.info("No predefined suspicious indicators were detected.")
            else:
                for w in warnings:
                    st.warning(f"⚠ {w}")

            st.markdown("### Safety Recommendations")
            for a in advice:
                st.success(f"• {a}")

    st.caption(
        "Disclaimer: This is a basic rule-based scanner. It identifies suspicious indicators "
        "but cannot confirm whether a job offer is genuine or fraudulent. "
        "Always verify employers independently."
    )


# ================= TAB 3: LINKEDIN OPTIMIZER =================

with tab3:
    st.subheader("💼 LinkedIn Profile & Bio Enhancer")
    st.write("Upgrade your LinkedIn About description and headline.")

    target_role = st.text_input(
        "Target Role / Field:",
        placeholder="Software Engineering Intern, Data Analyst",
        key="tab3_role"
    )

    current_bio = st.text_area(
        "Paste your current LinkedIn Bio / Draft Description:",
        height=150,
        placeholder="Write about your background, skills and goals...",
        key="tab3_bio"
    )

    if st.button("✨ Optimize LinkedIn Profile", key="tab3_btn"):
        if not current_bio.strip() or not target_role.strip():
            st.warning("Please fill in both your Target Role and Current Bio.")
        else:
            with st.spinner("Enhancing LinkedIn profile..."):
                optimized_res = optimize_linkedin_profile(
                    current_bio, target_role, user_api_key.strip()
                )

            st.markdown("---")
            st.subheader("🚀 Your AI-Optimized LinkedIn Profile")
            st.markdown(optimized_res)


# ================= TAB 4: RESUME BUILDER =================

with tab4:
    st.subheader("📄 Resume Builder")
    st.write("Create your professional resume and download it as a PDF.")

    st.markdown("### 👤 Personal Details")
    name = st.text_input("Full Name", key="resume_name")
    email = st.text_input("Email Address", key="resume_email")
    phone = st.text_input("Phone Number", key="resume_phone")

    st.markdown("### 🎓 Education")
    education = st.text_area(
        "Education Details",
        placeholder="Class 12 PCM, School Name, Year",
        key="resume_education"
    )

    st.markdown("### 💻 Skills")
    skills = st.text_area(
        "Your Skills",
        placeholder="Python, Communication, Teamwork",
        key="resume_skills"
    )

    st.markdown("### 🏆 Achievements")
    achievements = st.text_area(
        "Your Achievements",
        placeholder="Awards, certificates, competitions",
        key="resume_achievements"
    )

    st.markdown("### 📂 Projects")
    projects = st.text_area(
        "Your Projects",
        placeholder="Mention your academic or personal projects",
        key="resume_projects"
    )

    st.markdown("### 🌟 Other Information")
    hobbies = st.text_input("Hobbies and Interests", key="resume_hobbies")
    objective = st.text_area(
        "Career Objective",
        placeholder="Write your career goals",
        key="resume_objective"
    )

    if st.button("📄 Generate My Resume", key="tab4_btn"):
        if not name.strip() or not email.strip() or not education.strip():
            st.warning("Please fill in Name, Email and Education.")
        else:
            if REPORTLAB_AVAILABLE:
                pdf_file = generate_resume_pdf(
                    name, email, phone, education,
                    skills, achievements, projects,
                    hobbies, objective
                )
                st.success("Resume Generated Successfully!")
                st.download_button(
                    label="⬇️ Download Resume PDF",
                    data=pdf_file,
                    file_name="My_Resume.pdf",
                    mime="application/pdf"
                )
            else:
                txt_file = generate_resume_text(
                    name, email, phone, education,
                    skills, achievements, projects,
                    hobbies, objective
                )
                st.warning("PDF library (reportlab) not installed. Downloading as TXT instead.")
                st.download_button(
                    label="⬇️ Download Resume TXT",
                    data=txt_file,
                    file_name="My_Resume.txt",
                    mime="text/plain"
                )

