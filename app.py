from dotenv import load_dotenv
load_dotenv()

import base64
import streamlit as st
import os
import io
from PIL import Image 
import pdf2image
from pdf2image.exceptions import PDFInfoNotInstalledError
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None
import google.generativeai as genai

# ---------------- Gemini API Config ---------------- #
genai.configure(api_key=os.getenv("AIzaSyAbTyolZJnbbqncV_jBvK-larFCWbu7Cgw"))

def get_gemini_response(input_text, pdf_content, prompt):
    model = genai.GenerativeModel("gemini-1.5-flash")
    response = model.generate_content([input_text, pdf_content[0], prompt])
    return response.text

def input_pdf_setup(uploaded_file):
    if uploaded_file is not None:
        pdf_bytes = uploaded_file.read()

        # Try via pdf2image (Poppler)
        poppler_path = os.getenv("POPPLER_PATH")
        try:
            if poppler_path:
                images = pdf2image.convert_from_bytes(pdf_bytes, poppler_path=poppler_path)
            else:
                images = pdf2image.convert_from_bytes(pdf_bytes)
            first_page_img = images[0]
            img_byte_arr = io.BytesIO()
            first_page_img.save(img_byte_arr, format="JPEG")
            img_byte_arr = img_byte_arr.getvalue()
        except PDFInfoNotInstalledError:
            # Fallback to PyMuPDF (no external deps)
            if fitz is None:
                st.error("PDF rendering requires Poppler or PyMuPDF. Install Poppler and set POPPLER_PATH, or run: pip install PyMuPDF")
                raise
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            page = doc.load_page(0)
            pix = page.get_pixmap(dpi=150)
            img_byte_arr = pix.tobytes("jpeg")

        pdf_parts = [
            {
                "mime_type": "image/jpeg",
                "data": base64.b64encode(img_byte_arr).decode()
            }
        ]
        return pdf_parts
    else:
        raise FileNotFoundError("No file uploaded")

# ------------------ Streamlit UI ------------------ #
st.set_page_config(page_title="ATS Resume Expert", page_icon="📄", layout="centered")

# Custom CSS for Cute + Professional Look
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Poppins', sans-serif;
        color: #f8fafc;
    }

    .stApp {
        background: linear-gradient(135deg, #f9fafb, #dbeafe, #ede9fe);
        background-attachment: fixed;
    }

    .title {
        text-align: center;
        font-size: 2.8rem;
        font-weight: 700;
        color: #1e3a8a;
        margin-bottom: 0.5rem;
    }

    .subtitle {
        text-align: center;
        font-size: 1.1rem;
        color: #475569;
        margin-bottom: 2rem;
    }

    .feature-box {
        background: white;
        border: 2px solid #c7d2fe;
        border-radius: 12px;
        padding: 1rem;
        margin: 0.7rem 0;
        box-shadow: 0px 3px 12px rgba(0,0,0,0.05);
        color: #1e293b;
    }

    .stTextArea textarea, .stTextInput input {
        background: #ffffff !important;
        border: 2px solid #c7d2fe !important;
        border-radius: 12px !important;
        color: #1e293b !important;
        font-size: 0.95rem !important;
    }

    .stTextArea textarea:focus, .stTextInput input:focus {
        border-color: #6366f1 !important;
        box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.3) !important;
    }

    .stButton>button {
        background: linear-gradient(135deg, #6366f1, #8b5cf6);
        color: white;
        border-radius: 12px;
        padding: 0.6rem 1.5rem;
        font-weight: 600;
        border: none;
        transition: all 0.3s ease;
    }

    .stButton>button:hover {
        transform: scale(1.05);
        background: linear-gradient(135deg, #4f46e5, #7c3aed);
        box-shadow: 0px 4px 15px rgba(99, 102, 241, 0.4);
    }

    .stFileUploader label {
        font-weight: 600 !important;
        color: #1e3a8a !important;
    }

    .response-box {
        background: #ffffff;
        border: 2px solid #cbd5e1;
        padding: 1.5rem;
        border-radius: 12px;
        color: #1e293b;
        font-size: 1rem;
        margin-top: 1.5rem;
        box-shadow: 0px 4px 20px rgba(0,0,0,0.05);
    }

    .success-message {
        background: linear-gradient(135deg, #10b981, #34d399);
        color: white;
        padding: 0.8rem 1rem;
        border-radius: 10px;
        margin-top: 1rem;
        font-weight: 500;
        text-align: center;
    }
    </style>
""", unsafe_allow_html=True)

# ------------------ Welcome Page ------------------ #
if "started" not in st.session_state:
    st.session_state.started = False

if not st.session_state.started:
    st.markdown("<h1 class='title'>👋 Welcome to ATS Resume Expert</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>Your personal AI-powered Applicant Tracking System Assistant 🚀</p>", unsafe_allow_html=True)

    st.markdown("<div class='feature-box'>📌 Paste a Job Description for the role you’re applying</div>", unsafe_allow_html=True)
    st.markdown("<div class='feature-box'>📂 Upload your Resume (PDF format)</div>", unsafe_allow_html=True)
    st.markdown("<div class='feature-box'>🔍 Get Resume Analysis: Strengths & Weaknesses</div>", unsafe_allow_html=True)
    st.markdown("<div class='feature-box'>📈 See ATS Match Percentage + Missing Keywords</div>", unsafe_allow_html=True)

    if st.button("✨ Let’s Get Started"):
        st.session_state.started = True
        st.rerun()


else:
    # ------------------ ATS App ------------------ #
    st.markdown("<h1 class='title'>📊 ATS Resume Expert</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>Upload your resume and job description to see how well you match!</p>", unsafe_allow_html=True)

    input_text = st.text_area("📌 Paste Job Description:", key="input")

    uploaded_file = st.file_uploader("📂 Upload your Resume (PDF)", type=["pdf"])

    if uploaded_file is not None:
        st.markdown("<div class='success-message'>✅ PDF Uploaded Successfully</div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        submit1 = st.button("🔍 Tell Me About the Resume")
    with col2:
        submit3 = st.button("📈 Percentage Match")

    input_prompt1 = """
    You are an experienced Technical Human Resource Manager, your task is to review the provided resume against the job description. 
    Please share your professional evaluation on whether the candidate's profile aligns with the role. 
    Highlight the strengths and weaknesses of the applicant in relation to the specified job requirements.
    """

    input_prompt3 = """
    You are a skilled ATS (Applicant Tracking System) scanner with a deep understanding of data science and ATS functionality. 
    Your task is to evaluate the resume against the provided job description. 
    Give me the percentage of match if the resume matches the job description. 
    First the output should come as percentage, then keywords missing, and finally final thoughts.
    """

    if submit1:
        if uploaded_file is not None:
            pdf_content = input_pdf_setup(uploaded_file)
            response = get_gemini_response(input_prompt1, pdf_content, input_text)
            st.markdown("<div class='response-box'><h4>📝 Resume Analysis</h4>" + response + "</div>", unsafe_allow_html=True)
        else:
            st.warning("⚠️ Please upload a resume.")

    elif submit3:
        if uploaded_file is not None:
            pdf_content = input_pdf_setup(uploaded_file)
            response = get_gemini_response(input_prompt3, pdf_content, input_text)
            st.markdown("<div class='response-box'><h4>📊 Percentage Match</h4>" + response + "</div>", unsafe_allow_html=True)
        else:
            st.warning("⚠️ Please upload a resume.")
