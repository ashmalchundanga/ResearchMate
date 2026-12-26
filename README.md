# ResearchMate 🔬

**An open-source research paper assistant for reading, searching, and exploring scientific literature.**

ResearchMate is a web application that helps researchers and students work with scientific papers. Upload PDF documents, organize your research library, retrieve relevant passages, and ask questions based on the uploaded literature.

🌐 **Live Demo:** https://researchmate-fub3.onrender.com/

## ✨ Features

- **PDF Upload:** Upload and extract text from research papers.
- **Research Library:** Store and manage uploaded papers.
- **Paper Search:** Search your uploaded research collection.
- **Evidence-Based Retrieval:** Retrieve relevant passages from selected papers.
- **Paper Summaries:** Extract relevant sections and passages.
- **Multi-Paper Questions:** Search across multiple selected papers.
- **Optional AI Integration:** Generate AI-assisted answers when an API provider is configured.

## 🛠️ Technology Stack

- Python
- FastAPI
- SQLite
- PyMuPDF
- HTML, CSS and JavaScript
- GitHub Actions

## 🚀 Run Locally

### Requirements

- Python 3.10 or newer
- Git

### Installation

Clone the repository:

```bash
git clone https://github.com/ashmalchundanga/ResearchMate.git
cd ResearchMate/researchmate-v2
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/macOS:**
```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
uvicorn app:app --reload
```

Open:

http://127.0.0.1:8000

## 🧠 How It Works

1. Upload research papers in PDF format.
2. ResearchMate extracts readable text from the documents.
3. The retrieval system identifies relevant passages based on your question.
4. Results are displayed with their source paper and page information.
5. If an AI provider is configured, the retrieved evidence can also be used to generate an answer.

**Note:** Without an AI provider, ResearchMate operates in retrieval mode. It does not generate full AI-written answers. Scanned PDFs requiring OCR are not currently supported.

## 🧪 Testing

The project includes automated tests and a GitHub Actions workflow.

Tests run automatically when changes are pushed to the main branch or a pull request is opened.

## 🗂️ Project Structure

```text
ResearchMate/
├── .github/
│   └── workflows/
│       └── tests.yml
├── researchmate-v2/
│   ├── app.py
│   ├── requirements.txt
│   ├── static/
│   │   ├── app.js
│   │   ├── index.html
│   │   └── styles.css
│   └── tests/
│       └── test_app.py
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
└── README.md
```

## 🤝 Contributing

Contributions, bug reports, feature suggestions, and improvements are welcome.

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a pull request.

## 🔐 Security

For security-related concerns, please read [SECURITY.md](SECURITY.md).

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
