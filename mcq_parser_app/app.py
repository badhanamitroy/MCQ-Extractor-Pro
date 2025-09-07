from flask import Flask, render_template, request, send_file, jsonify
import re
from docx import Document
import csv
import io
import json
import webbrowser
import threading

app = Flask(__name__)  # <-- define app FIRST

def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")

def extract_mcqs(text):
    mcqs = []

    # Split questions more flexibly: accepts 1.  1) 01. etc.
    questions = re.split(r'(?m)^\s*\d+\s*[.)]\s*', text)

    for q in questions:
        q = q.strip()
        if not q:
            continue

        # Extract options
        opt_matches = re.findall(
            r'([A-Da-d])\s*[.)]\s*(.*?)(?=(?:[A-Da-d]\s*[.)]|Ans|Answer|$))',
            q,
            re.DOTALL
        )
        options_dict = {o[0].upper(): o[1].strip().replace("\n", " ") for o in opt_matches}

        # Extract question text
        question_text = q.split(opt_matches[0][0] + '.')[0].strip() if opt_matches else q

        # Extract answer
        ans_match = re.search(r'Ans(?:wer)?[:।]?\s*([A-Da-d])', q, re.IGNORECASE)
        answer = ans_match.group(1).upper() if ans_match else ''

        if all(k in options_dict for k in ["A", "B", "C", "D"]):
            mcqs.append({
                "Ques no.": len(mcqs) + 1,
                "Question": question_text,
                "Option A": options_dict["A"],
                "Option B": options_dict["B"],
                "Option C": options_dict["C"],
                "Option D": options_dict["D"],
                "Answer": answer
            })

    return mcqs

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    if request.method == "POST":
        text = request.form["mcq_text"]
        result = extract_mcqs(text)
    return render_template("index.html", result=result)

@app.route("/download_docx", methods=["POST"])
def download_docx():
    mcqs = request.json.get("mcqs", [])
    doc = Document()
    doc.add_heading("Extracted MCQs", 0)

    for mcq in mcqs:
        doc.add_paragraph(f"{mcq['Ques no.']}. {mcq['Question']}")
        doc.add_paragraph(f"A. {mcq['Option A']}")
        doc.add_paragraph(f"B. {mcq['Option B']}")
        doc.add_paragraph(f"C. {mcq['Option C']}")
        doc.add_paragraph(f"D. {mcq['Option D']}")
        doc.add_paragraph(f"Answer: {mcq['Answer']}")
        doc.add_paragraph("")

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="mcqs.docx")

@app.route("/download_csv", methods=["POST"])
def download_csv():
    mcqs = request.json.get("mcqs", [])
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["Ques no.", "Question", "Option A", "Option B", "Option C", "Option D", "Answer"])
    writer.writeheader()
    for mcq in mcqs:
        writer.writerow(mcq)
    buf.seek(0)
    return send_file(
        io.BytesIO(buf.getvalue().encode("utf-8-sig")),
        as_attachment=True,
        download_name="mcqs.csv",
        mimetype="text/csv"
    )

@app.route("/download_json", methods=["POST"])
def download_json():
    mcqs = request.json.get("mcqs", [])
    buf = io.BytesIO()
    buf.write(json.dumps(mcqs, indent=4, ensure_ascii=False).encode("utf-8"))
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name="mcqs.json",
        mimetype="application/json"
    )

# ===== START SERVER =====
if __name__ == "__main__":
    threading.Timer(1, open_browser).start()
    app.run(debug=False)
