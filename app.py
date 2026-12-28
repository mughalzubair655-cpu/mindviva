import hashlib
import html
import streamlit as st
from helpers import (read_file, make_questions, evaluate, speak,
                     transcribe, build_report, MAX_CHARS)

st.set_page_config(page_title="VivaMind", page_icon="🎓", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:wght@600&family=Public+Sans:wght@400;600&display=swap');
.stApp, .stApp p, .stApp label, .stApp button {font-family:'Public Sans',sans-serif}
.block-container {max-width:860px; padding-top:4.5rem}
h1,h2,h3,.question {font-family:'Newsreader',Georgia,serif !important; color:#14324a}
.masthead {border-bottom:3px double #14324a; margin-bottom:1.5rem; padding-bottom:.6rem}
.masthead b {font:600 2.1rem 'Newsreader',Georgia,serif; color:#14324a}
.masthead span {display:block; color:#566573}
.question {background:#fff; border:1px solid #d5dde3; border-left:6px solid #0f766e;
  border-radius:4px; padding:1.3rem 1.5rem; font-size:1.45rem; margin:.5rem 0 1rem}
.stButton button, .stDownloadButton button {border-radius:4px; min-height:2.8rem}
[data-testid="stMetric"] {background:#fff; border:1px solid #d5dde3; border-radius:4px; padding:1rem}
</style>
<div class="masthead"><b>VivaMind</b><span>Practise your viva before the real one</span></div>""",
            unsafe_allow_html=True)
s = st.session_state


def restart():
    for key in list(s.keys()):
        del s[key]


# Screen 1: setup
if "questions" not in s:
    with st.sidebar:
        st.header("Viva settings")
        level = st.select_slider("Difficulty", ["Easy", "Intermediate", "Hard"])
        count = st.select_slider("Number of questions", [5, 10, 15, 20])
        mode = st.radio("Answer mode", ["Written", "Voice", "Both"])
    st.subheader("Add your study material")
    st.write("The examiner asks questions only from the files you upload.")
    files = st.file_uploader("Notes, report, slides or code",
                             type=["pdf", "docx", "pptx", "txt", "py"],
                             accept_multiple_files=True)

    if st.button("Start viva", type="primary", use_container_width=True):
        if not files:
            st.warning("Upload at least one file first.")
            st.stop()
        try:
            with st.spinner("Preparing your questions..."):
                share = MAX_CHARS // len(files)
                text = "\n\n".join(f"FILE: {f.name}\n{read_file(f)[:share]}" for f in files)
                if len(text.strip()) < 200:
                    st.error("Very little text found. Scanned PDFs are not supported.")
                    st.stop()
                questions = make_questions(text, level, count)
            s.update(questions=questions, text=text, mode=mode, level=level, results=[])
            st.rerun()
        except Exception as e:
            st.error(f"Could not start: {e}")

# Screen 2: viva
elif len(s.results) < len(s.questions):
    i = len(s.results)
    q = s.questions[i]
    st.progress(i / len(s.questions), text=f"Question {i + 1} of {len(s.questions)}")
    with st.sidebar:
        st.header("Session")
        st.write(f"Difficulty: {s.level}")
        st.write(f"Answer mode: {s.mode}")
        for n, r in enumerate(s.results, 1):
            st.write(f"Question {n}: {r['score']}/10")
    st.markdown(f'<div class="question">{html.escape(q["question"])}</div>',
                unsafe_allow_html=True)

    if s.mode != "Written":
        try:
            if s.get("spoken_for") != i:
                s.speech = speak(q["question"])
                s.spoken_for = i
            st.audio(s.speech, format="audio/mp3")
        except Exception:
            st.info("Question audio is unavailable right now.")

        audio = st.audio_input("Record your answer", key=f"audio{i}")
        if audio:
            digest = hashlib.md5(audio.getvalue()).hexdigest()
            if s.get("heard") != digest:
                try:
                    s[f"answer{i}"] = transcribe(audio.getvalue())
                    s.heard = digest
                except Exception as e:
                    st.error(f"Could not transcribe: {e}")

    label = "Your answer" if s.mode != "Voice" else "Transcript of your answer"
    answer = st.text_area(label, key=f"answer{i}", disabled=s.mode == "Voice")

    left, right = st.columns(2)
    submit = left.button("Submit answer", type="primary")
    skip = right.button("Skip question")
    if submit and not answer.strip():
        st.warning("Give an answer first, or skip the question.")
    elif submit or skip:
        try:
            if skip:
                result = {"score": 0, "feedback": "Skipped.",
                          "ideal_answer": q["ideal_answer"]}
            else:
                with st.spinner("Checking your answer..."):
                    result = evaluate(q, answer, s.text)
            s.results.append({**q, **result, "answer": "" if skip else answer})
            st.rerun()
        except Exception as e:
            st.error(f"Could not check the answer: {e}")

    if s.results:
        last = s.results[-1]
        with st.expander(f"Previous answer: {last['score']}/10"):
            st.write(last["feedback"])
            st.write("**Better answer:**", last["ideal_answer"])
    st.button("End and start again", on_click=restart)

# Screen 3: report
else:
    scores = [r["score"] for r in s.results]
    percent = round(sum(scores) / (len(scores) * 10) * 100)
    st.header("Viva report")
    c1, c2, c3 = st.columns(3)
    c1.metric("Overall score", f"{percent}%")
    c2.metric("Questions", len(scores))
    c3.metric("Scored 7 or more", sum(x >= 7 for x in scores))
    st.subheader("Score by question")
    st.bar_chart({"Score": {f"Q{n:02d}": v for n, v in enumerate(scores, 1)}}, color="#0f766e")

    strong = sorted({r["topic"] for r in s.results if r["score"] >= 7})
    weak = sorted({r["topic"] for r in s.results if r["score"] < 5})
    st.write("**Strong topics:**", ", ".join(strong) or "None yet")
    st.write("**Revise these:**", ", ".join(weak) or "No weak topics")

    for n, r in enumerate(s.results, 1):
        with st.expander(f"Q{n}. {r['question']} ({r['score']}/10)"):
            st.write("**Your answer:**", r["answer"] or "-")
            st.write("**Feedback:**", r["feedback"])
            st.write("**Better answer:**", r["ideal_answer"])

    st.download_button("Download report", build_report(s.results, percent, s.level),
                       "viva_report.txt")
    st.button("New viva", on_click=restart)
