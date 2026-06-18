from flask import Flask, render_template, request, send_file
import PyPDF2
from groq import Groq
from fpdf import FPDF
from docx import Document
import os
from werkzeug.utils import secure_filename

# =========================
# GROQ API KEY
# =========================
import os
from groq import Groq

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)# =========================
# FLASK APP
# =========================
app = Flask(__name__)

# =========================
# GLOBAL VARIABLES
# =========================
generated_questions = ""
generated_answers = ""

college_name_global = ""
subject_name_global = ""
duration_global = ""
marks_global = ""
department_global = ""
faculty_global = ""
exam_type_global = ""
logo_filename_global = ""

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# =========================
# HOME PAGE
# =========================
@app.route('/')
def home():
    return render_template('index.html')


@app.route('/upload')
def upload():
    return render_template('upload.html')


# =========================
# GENERATE QUESTION PAPER
# =========================
@app.route('/generate', methods=['POST'])
def generate():

    global generated_questions
    global generated_answers
    global college_name_global
    global subject_name_global
    global duration_global
    global marks_global
    global department_global
    global faculty_global
    global exam_type_global
    global logo_filename_global

    file = request.files['syllabus']
    logo = request.files.get('logo')

    college_name = request.form['college_name']
    department = request.form['department']
    subject_name = request.form['subject_name']
    faculty_name = request.form['faculty_name']
    exam_type = request.form['exam_type']
    duration = request.form['duration']
    marks = request.form['marks']
    difficulty = request.form['difficulty']

    answer_key = request.form.get("answer_key")

    college_name_global = college_name
    subject_name_global = subject_name
    duration_global = duration
    marks_global = marks
    department_global = department
    faculty_global = faculty_name
    exam_type_global = exam_type

    # Save Logo
    logo_filename_global = ""

    if logo and logo.filename != "":
        filename = secure_filename(logo.filename)
        logo_path = os.path.join(UPLOAD_FOLDER, filename)
        logo.save(logo_path)
        logo_filename_global = filename

    # Read PDF
    pdf_reader = PyPDF2.PdfReader(file)

    text = ""
    for page in pdf_reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted

    # Prompt
    prompt = f"""
Generate a professional university examination paper.

College Name: {college_name}
Department: {department}
Subject: {subject_name}
Faculty: {faculty_name}
Exam Type: {exam_type}
Duration: {duration}
Maximum Marks: {marks}
Difficulty: {difficulty}

Instructions:
1. Answer all questions.
2. Assume suitable data wherever necessary.

SECTION - A
(5 × 2 = 10 Marks)

Generate exactly 5 short questions.

SECTION - B
(5 × 10 = 50 Marks)

Generate exactly 5 long questions.

Rules:
- Questions should come only from the syllabus.
- Do not generate answers.
- Do not repeat questions.
- Format exactly like a real university examination paper.

Syllabus:
{text[:2000]}
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )

        questions = response.choices[0].message.content

    except Exception as e:
        return f"<h2>Groq API Error</h2><pre>{str(e)}</pre>"

    answers = ""

    if answer_key:
        try:
            answer_response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {
                        "role": "user",
                        "content": f"Provide detailed answers for:\n\n{questions}"
                    }
                ]
            )

            answers = answer_response.choices[0].message.content

        except:
            answers = "Unable to generate answer key."

    generated_questions = questions
    generated_answers = answers

    logo_html = ""

    if logo_filename_global != "":
        logo_html = (
            f'<img src="/static/uploads/{logo_filename_global}" '
            f'width="120"><br><br>'
        )

    return f"""
    <div align="center">
        {logo_html}
        <h1>{college_name}</h1>
        <h2>{subject_name}</h2>
        <h3>{department}</h3>
    </div>

    <hr>

    <b>Faculty:</b> {faculty_name}<br>
    <b>Exam Type:</b> {exam_type}<br>
    <b>Duration:</b> {duration}<br>
    <b>Maximum Marks:</b> {marks}

    <hr>

    <h2 align="center">QUESTION PAPER</h2>

    <pre style="
    background:white;
    padding:30px;
    border-radius:20px;
    box-shadow:0px 0px 15px lightgray;
    font-size:17px;
    line-height:1.8;
    ">
{questions}
    </pre>

    <pre>{answers}</pre>

    <br>

    <a href="/download">
        <button style="padding:10px 20px;">
            📄 Download PDF
        </button>
    </a>

    <a href="/download_word">
        <button style="padding:10px 20px;">
            📝 Download Word
        </button>
    </a>

    <button onclick="window.print()" style="padding:10px 20px;">
        🖨️ Print Paper
    </button>
    """


# =========================
# DOWNLOAD PDF
# =========================
@app.route('/download')
def download():

    global generated_questions
    global college_name_global
    global subject_name_global
    global duration_global
    global marks_global
    global department_global
    global faculty_global
    global exam_type_global
    global logo_filename_global

    pdf = FPDF()
    pdf.add_page()

    if logo_filename_global != "":
        logo_path = os.path.join(
            UPLOAD_FOLDER,
            logo_filename_global
        )

        if os.path.exists(logo_path):
            pdf.image(logo_path, x=85, y=10, w=30)
            pdf.ln(35)

    pdf.set_font("Arial", "B", 18)
    pdf.cell(0, 12, college_name_global, ln=True, align="C")

    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, department_global, ln=True, align="C")
    pdf.cell(0, 10, subject_name_global, ln=True, align="C")

    pdf.ln(5)

    pdf.set_font("Arial", size=12)

    pdf.cell(95, 10, f"Exam Type : {exam_type_global}")
    pdf.cell(95, 10, f"Faculty : {faculty_global}", ln=True)

    pdf.cell(95, 10, f"Duration : {duration_global}")
    pdf.cell(95, 10, f"Marks : {marks_global}", ln=True)

    pdf.ln(5)

    pdf.set_font("Arial", "B", 13)
    pdf.cell(0, 10, "QUESTION PAPER", ln=True)

    safe_questions = generated_questions.encode(
        "latin-1",
        "replace"
    ).decode("latin-1")

    pdf.set_font("Arial", size=11)
    pdf.multi_cell(0, 8, safe_questions)

    pdf.output("QuestionPaper.pdf")

    return send_file(
        "QuestionPaper.pdf",
        as_attachment=True
    )


# =========================
# DOWNLOAD WORD
# =========================
@app.route('/download_word')
def download_word():

    global generated_questions
    global generated_answers
    global college_name_global
    global subject_name_global
    global duration_global
    global marks_global
    global department_global
    global faculty_global
    global exam_type_global

    doc = Document()

    doc.add_heading(college_name_global, level=1)
    doc.add_heading(subject_name_global, level=2)

    doc.add_paragraph(f"Department : {department_global}")
    doc.add_paragraph(f"Faculty : {faculty_global}")
    doc.add_paragraph(f"Exam Type : {exam_type_global}")
    doc.add_paragraph(f"Duration : {duration_global}")
    doc.add_paragraph(f"Maximum Marks : {marks_global}")

    doc.add_heading("QUESTION PAPER", level=2)
    doc.add_paragraph(generated_questions)

    if generated_answers != "":
        doc.add_heading("ANSWER KEY", level=2)
        doc.add_paragraph(generated_answers)

    doc.save("QuestionPaper.docx")

    return send_file(
        "QuestionPaper.docx",
        as_attachment=True
    )


if __name__ == "__main__":
    app.run(debug=True)
