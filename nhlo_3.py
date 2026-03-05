import streamlit as st
import pandas as pd
import os
import json
import uuid
from datetime import datetime

# ------------------------------------------------
# CONFIGURATION
# ------------------------------------------------

st.set_page_config(
    page_title="IsiZulu Survey Platform",
    layout="wide"
)

SURVEY_FOLDER = "surveys"
RESPONSE_FOLDER = "responses"

os.makedirs(SURVEY_FOLDER, exist_ok=True)
os.makedirs(RESPONSE_FOLDER, exist_ok=True)

# ------------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------------

def save_survey(name, data):

    path = os.path.join(SURVEY_FOLDER, f"{name}.json")

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def load_surveys():

    return [
        f.replace(".json", "")
        for f in os.listdir(SURVEY_FOLDER)
        if f.endswith(".json")
    ]


def load_survey(name):

    path = os.path.join(SURVEY_FOLDER, f"{name}.json")

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_link(survey_name):

    # If deployed on Streamlit Cloud, set BASE_URL in secrets
    if "BASE_URL" in st.secrets:
        base_url = st.secrets["BASE_URL"]

    else:
        # fallback for local development
        base_url = "http://localhost:8501"

    return f"{base_url}/?survey={survey_name}"


def save_response(survey_name, responses):

    survey = load_survey(survey_name)

    mapped = {
        "participant_id": responses["participant_id"],
        "timestamp": responses["timestamp"]
    }

    for q in survey["questions"]:
        mapped[q["text"]] = responses.get(q["id"])

    df = pd.DataFrame([mapped])

    path = os.path.join(RESPONSE_FOLDER, f"{survey_name}_responses.csv")

    if os.path.exists(path):
        df.to_csv(path, mode="a", header=False, index=False)
    else:
        df.to_csv(path, index=False)


# ------------------------------------------------
# QUERY PARAMETERS
# ------------------------------------------------

params = st.query_params
survey_from_link = params.get("survey")

# ------------------------------------------------
# SIDEBAR
# ------------------------------------------------

st.sidebar.title("Survey Menu")

mode = st.sidebar.radio(
    "Select Mode",
    [
        "Create Survey",
        "Take Survey",
        "Download Responses"
    ]
)

# =================================================
# CREATE SURVEY
# =================================================

if mode == "Create Survey":

    st.title("Create New Survey")

    survey_name = st.text_input("Survey Name")

    survey_description = st.text_area("Survey Description")

    if "questions" not in st.session_state:
        st.session_state.questions = []

    st.subheader("Add Question")

    q_text = st.text_area("Question text")

    q_type = st.selectbox(
        "Question Type",
        [
            "Likert Scale",
            "Multiple Choice",
            "Open Text"
        ]
    )

    if q_type == "Likert Scale":
        min_val = st.number_input("Minimum value", value=1)
        max_val = st.number_input("Maximum value", value=7)

    if q_type == "Multiple Choice":
        options = st.text_area("Options (comma separated)")

    if st.button("Add Question"):

        question = {
            "id": str(uuid.uuid4()),
            "text": q_text,
            "type": q_type
        }

        if q_type == "Likert Scale":
            question["scale"] = list(range(min_val, max_val + 1))

        if q_type == "Multiple Choice":
            question["options"] = [o.strip() for o in options.split(",")]

        st.session_state.questions.append(question)

        st.success("Question added")

    st.divider()

    st.subheader("Current Questions")

    for i, q in enumerate(st.session_state.questions):
        st.write(f"{i+1}. {q['text']} ({q['type']})")

    if st.button("Save Survey"):

        if survey_name == "":
            st.error("Please enter a survey name")

        else:

            survey = {
                "title": survey_name,
                "description": survey_description,
                "questions": st.session_state.questions
            }

            save_survey(survey_name, survey)

            link = generate_link(survey_name)

            st.success("Survey saved successfully")

            st.subheader("Share this link with participants")

            st.code(link)

            st.session_state.questions = []

# =================================================
# TAKE SURVEY
# =================================================

elif mode == "Take Survey":

    st.title("Take Survey")

    surveys = load_surveys()

    if not surveys:
        st.warning("No surveys available")

    else:

        if survey_from_link and survey_from_link in surveys:
            selected = survey_from_link
        else:
            selected = st.selectbox("Select Survey", surveys)

        survey = load_survey(selected)

        st.header(survey["title"])

        st.write(survey.get("description", ""))

        responses = {
            "participant_id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat()
        }

        total_questions = len(survey["questions"])

        for i, q in enumerate(survey["questions"]):

            st.progress((i + 1) / total_questions)

            st.subheader(q["text"])

            if q["type"] == "Likert Scale":

                response = st.radio(
                    "Select:",
                    q["scale"],
                    key=q["id"]
                )

            elif q["type"] == "Multiple Choice":

                response = st.selectbox(
                    "Select:",
                    q["options"],
                    key=q["id"]
                )

            else:

                response = st.text_area(
                    "Your answer:",
                    key=q["id"]
                )

            responses[q["id"]] = response

        if st.button("Submit"):

            save_response(selected, responses)

            st.success("Responses submitted. Thank you!")

# =================================================
# DOWNLOAD RESPONSES
# =================================================

elif mode == "Download Responses":

    st.title("Download Responses")

    surveys = load_surveys()

    if not surveys:
        st.warning("No surveys found")

    else:

        selected = st.selectbox("Select Survey", surveys)

        path = os.path.join(
            RESPONSE_FOLDER,
            f"{selected}_responses.csv"
        )

        if os.path.exists(path):

            df = pd.read_csv(path)

            st.dataframe(df)

            with open(path, "rb") as f:

                st.download_button(
                    label="Download CSV",
                    data=f,
                    file_name=f"{selected}_responses.csv",
                    mime="text/csv"
                )

        else:
            st.warning("No responses yet.")