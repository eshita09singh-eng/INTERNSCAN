import streamlit as st
import re
import json
import io
from google import genai


# ================= JOB SCAM DETECTOR =================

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


# ================= AI SCAM ANALYSIS =================

def evaluate_with_ai(text, email, api_key):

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

            score = max(
                0, min(100, int(data.get("risk_score", 50)))
            )

            return (
                score,
                data.get("verdict", "MODERATE RISK"),
                data.get("reasons", ["Analyzed by AI."])
            )

        return evaluate_heuristics(text, email)

    except Exception:

        st.warning("AI scan unavailable. Using basic analysis.")

        return evaluate_heuristics(text, email)


# ================= LINKEDIN PROFILE OPTIMIZER =================

def optimize_linkedin_profile(current_bio, target_role, api_key):

    if not api_key:
        return f"""
**Professional Headline:** Aspiring {target_role}

**About / Summary:**
{current_bio}

**Core Skills:**
- Problem Solving
- Teamwork
- Communication
- Data Analysis

Enter a Gemini API key for AI enhancement.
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


# ================= SIMPLE RESUME BUILDER =================

def generate_resume(name, email, phone, education,
                    skills, achievements, projects,
                    hobbies, objective):

    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    import textwrap

    buffer = io.BytesIO()

    pdf = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4
    y = 800

    # Resume heading
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(200, y, "MY RESUME")

    y -= 50

    # Resume details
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


# Creating three tabs

tab1, tab2, tab3 = st.tabs([
    "🔍 Job Scam Detector",
    "💼 LinkedIn Profile Optimizer",
    "📄 Resume Builder"
])


# ================= TAB 1: JOB SCAM DETECTOR =================

with tab1:

    st.subheader("🔍 Scan a Job Posting / Recruiter Details")

    text_input = st.text_area(
        "Paste the Job Description text here:",
        height=160,
        placeholder="Paste job posting or email content here..."
    )

    email_input = st.text_input(
        "Recruiter's Email Address (Optional):",
        placeholder="hr@company.com"
    )

    if st.button("🚀 Run Risk Analysis"):

        if not text_input.strip():

            st.warning("Please paste some text content to analyze.")

        else:

            with st.spinner("Analyzing threat vectors..."):

                if user_api_key.strip():

                    score, verdict, reasons = evaluate_with_ai(
                        text_input,
                        email_input,
                        user_api_key.strip()
                    )

                else:

                    score, verdict, reasons = evaluate_heuristics(
                        text_input,
                        email_input
                    )

            st.markdown("---")

            st.subheader("🎯 Scan Evaluation Report")

            st.write(
                f"**Aggregated Risk Index: {score}/100**"
            )

            st.progress(score / 100)

            if score >= 50:

                st.error(
                    f"🚨 Final Classification Verdict: {verdict}"
                )

            elif score >= 25:

                st.warning(
                    f"⚠️ Final Classification Verdict: {verdict}"
                )

            else:

                st.success(
                    f"✅ Final Classification Verdict: {verdict}"
                )

            st.markdown("### 📋 Risk Factor Analysis Breakdown")

            for reason in reasons:

                if score >= 50:
                    st.error(reason)

                elif score >= 25:
                    st.warning(reason)

                else:
                    st.success(reason)


# ================= TAB 2: LINKEDIN OPTIMIZER =================

with tab2:

    st.subheader("💼 LinkedIn Profile & Bio Enhancer")

    st.write(
        "Upgrade your LinkedIn About description and headline."
    )

    target_role = st.text_input(
        "Target Role / Field:",
        placeholder="Software Engineering Intern, Data Analyst"
    )

    current_bio = st.text_area(
        "Paste your current LinkedIn Bio / Draft Description:",
        height=150,
        placeholder="Write about your background, skills and goals..."
    )

    if st.button("✨ Optimize LinkedIn Profile"):

        if not current_bio.strip() or not target_role.strip():

            st.warning(
                "Please fill in both your Target Role and Current Bio."
            )

        else:

            with st.spinner("Enhancing LinkedIn profile..."):

                optimized_res = optimize_linkedin_profile(
                    current_bio,
                    target_role,
                    user_api_key.strip()
                )

            st.markdown("---")

            st.subheader("🚀 Your AI-Optimized LinkedIn Profile")

            st.markdown(optimized_res)


# ================= TAB 3: RESUME BUILDER =================

with tab3:

    st.subheader("📄 Resume Builder")

    st.write(
        "Create your professional resume and download it as a PDF."
    )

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

    hobbies = st.text_input(
        "Hobbies and Interests",
        key="resume_hobbies"
    )

    objective = st.text_area(
        "Career Objective",
        placeholder="Write your career goals",
        key="resume_objective"
    )

    if st.button("📄 Generate My Resume"):

        if not name.strip() or not email.strip() or not education.strip():

            st.warning(
                "Please fill in Name, Email and Education."
            )

        else:

            pdf_file = generate_resume(
                name,
                email,
                phone,
                education,
                skills,
                achievements,
                projects,
                hobbies,
                objective
            )

            st.success("Resume Generated Successfully!")

            st.download_button(
                label="⬇️ Download Resume PDF",
                data=pdf_file,
                file_name="My_Resume.pdf",
                mime="application/pdf"
            )
          
