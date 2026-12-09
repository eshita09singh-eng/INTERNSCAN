import streamlit as st
# LINKEDIN PROFILE OPTIMIZER
st.title("LinkedIn Profile Optimizer")
st.write("Improve your LinkedIn profile according to your career goals.")
# Career skills database
career_skills = {"Python Developer": ["Python", "OOP", "SQL","Data Structures", "Git", "Problem Solving"],"Data Analyst": ["Python", "SQL", "Excel","Power BI", "Data Visualization", "Statistics"
    ],

    "Web Developer": [
        "HTML", "CSS", "JavaScript",
        "Python", "SQL", "Git"
    ],

    "Machine Learning Engineer": [
        "Python", "Machine Learning",
        "Statistics", "Pandas", "NumPy",
        "Scikit-learn"
    ]
}

# User inputs

bio = st.text_area(
    "Enter your existing LinkedIn About section",
    placeholder="Paste your LinkedIn bio here..."
)

role = st.selectbox(
    "Select your target career role",
    list(career_skills.keys())
)

# Profile analysis function

def analyze_profile(bio, role):

    required_skills = career_skills[role]

    bio = bio.lower()

    found_skills = []
    missing_skills = []

    for skill in required_skills:

        if skill.lower() in bio:
            found_skills.append(skill)

        else:
            missing_skills.append(skill)

    return found_skills, missing_skills


# Analyze button

if st.button("Analyze My Profile"):

    if bio.strip() == "":
        st.warning("Please enter your LinkedIn bio first.")

    else:

        found, missing = analyze_profile(bio, role)

        st.subheader("Profile Analysis")

        st.write("Skills Found:")
        st.write(found)

        st.write("Skills You Could Highlight:")
        st.write(missing)
