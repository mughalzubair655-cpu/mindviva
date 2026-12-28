# VivaMind
AI voice and text viva examiner built with Python, Streamlit and the Groq API.

## Run it (Windows)
1. Unzip and open the `VivaMind` folder in VS Code.
2. `python -m venv venv`
3. `venv\Scripts\activate`
4. `pip install -r requirements.txt`
5. Put your key from console.groq.com in `.streamlit/secrets.toml`.
6. `streamlit run app.py`

Test first with `sample_data/notes.txt`.

## How it works
Upload files -> text is extracted -> Groq writes questions -> you answer by typing
or speaking (Whisper transcribes) -> Groq scores each answer -> final report.

## Limits
- Only about 12,000 characters are used, shared equally between files.
- No vector database (not RAG). Scanned PDFs are not read.
- History is not saved after you close the page; download the report.
- Internet is needed. Allow microphone access for voice answers.
