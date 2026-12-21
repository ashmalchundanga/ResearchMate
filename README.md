# 🔬 ResearchMate

### Your Research Companion for Understanding Scientific Literature

[![Live Demo](https://img.shields.io/badge/Live-Demo-brightgreen)](https://researchmate-fub3.onrender.com/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**ResearchMate** is an open-source research assistant designed to help students, researchers and academics interact with scientific literature more efficiently.

Reading and understanding research papers can be time-consuming. ResearchMate simplifies this process by allowing users to upload scientific PDFs, retrieve relevant information, ask questions and generate structured summaries.

🌐 **Try ResearchMate:** https://researchmate-fub3.onrender.com/

⭐ If you find this project useful, consider giving it a star!

---

## 📌 Table of Contents

- [About the Project](#-about-the-project)
- [Key Features](#-key-features)
- [How It Works](#-how-it-works)
- [Technology Stack](#-technology-stack)
- [Free Usage Without an API Key](#-free-usage-without-an-api-key)
- [Getting Started](#-getting-started)
- [Environment Configuration](#-environment-configuration)
- [Project Structure](#-project-structure)
- [Limitations](#-limitations)
- [Future Improvements](#-future-improvements)
- [Contributing](#-contributing)
- [License](#-license)
- [Author](#-author)

---

## 📖 About the Project

ResearchMate aims to make scientific literature more accessible.

Students and researchers frequently need to:

- Understand complex research papers.
- Identify important findings.
- Locate specific methodologies.
- Retrieve information from lengthy PDFs.
- Compare information across research papers.
- Organise their research literature.

ResearchMate provides a simple platform for interacting with uploaded research documents.

The project also focuses on accessibility by supporting a retrieval-based mode that does not require a paid AI API subscription.

## ✨ Key Features

### 1. Scientific PDF Upload

- Upload research papers in PDF format.
- Extract readable text from documents.
- Preserve page-level information.
- Support PDF files up to 25 MB.

### 2. Research Paper Exploration

- Access extracted paper content.
- Retrieve relevant passages.
- Locate information using keywords.
- Maintain a searchable collection of uploaded papers.

### 3. Research Question Answering

Ask questions about uploaded research papers.

ResearchMate retrieves relevant passages and provides supporting page references.

When an AI provider is configured, it can generate synthesised answers using the retrieved evidence.

### 4. Research Paper Summarisation

Generate structured summaries covering:

- Research question
- Methods
- Key findings
- Limitations

Page references are included to help users locate the original information.

### 5. Multi-Paper Retrieval

- Select multiple research papers.
- Retrieve relevant passages across selected documents.
- Compare information from different sources.

### 6. Research Organisation

- Create research collections.
- Add papers to collections.
- Browse organised research documents.
- Remove uploaded papers when no longer needed.

---

## ⚙️ How It Works

ResearchMate follows an evidence-first document retrieval workflow.

1. **Upload:** The user uploads a scientific PDF.
2. **Extraction:** PyMuPDF extracts readable text from the document.
3. **Processing:** Extracted text is divided into smaller passages.
4. **Retrieval:** A keyword-based retrieval mechanism identifies relevant passages.
5. **Response:** Relevant passages are returned with page references. If an AI provider is configured, the retrieved evidence is used to generate a synthesised response.

This approach helps connect answers to the original research document.

---

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Backend | Python |
| Web Framework | FastAPI |
| PDF Processing | PyMuPDF |
| Database | SQLite |
| HTTP Requests | HTTPX |
| Environment Configuration | python-dotenv |
| File Uploads | Python Multipart |
| Frontend | HTML, CSS and JavaScript |
| Deployment | Render |

---

## 🆓 Free Usage Without an API Key

One of the main goals of ResearchMate is accessibility.

ResearchMate supports two operating modes.

### Mode 1: Retrieval Mode

Works without an external AI API key.

Users can:
- Upload research PDFs.
- Extract readable text.
- Retrieve relevant passages.
- View supporting page references.
- Access extracted information.

The retrieval system uses keyword-based matching rather than an external language model.

### Mode 2: AI-Assisted Mode

An optional OpenAI-compatible API can be configured.

This enables:
- Synthesised research answers.
- AI-assisted paper summaries.
- Responses grounded in retrieved paper excerpts.

**Important:** External AI API usage may involve charges depending on the provider and its pricing. ResearchMate does not include a free API subscription.

---

## 🚀 Getting Started

You can run ResearchMate locally.

### Prerequisites

- Python 3.10 or later.
- Git.
- pip.

### 1. Clone the repository

```bash
git clone https://github.com/ashmalchundanga/ResearchMate.git
```

### 2. Enter the project directory

```bash
cd ResearchMate
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root.

You can use `.env.example` as a template.

For retrieval-only usage, no API key is required.

### 6. Start the application

```bash
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

### 7. Open ResearchMate

Visit:

http://127.0.0.1:8000

---

## 🔐 Environment Configuration

AI integration is optional.

Example `.env` configuration:

```env
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

For retrieval-only usage, leave `OPENAI_API_KEY` empty.

Never commit your actual API keys or `.env` file to GitHub.

---

## 📁 Project Structure

```text
ResearchMate/
│
├── researchmate-v2/
│
├── static/
│   └── index.html
│
├── app.py
│
├── requirements.txt
│
├── .env.example
│
├── .gitignore
│
├── LICENSE
│
└── README.md
```

---

## ⚠️ Limitations

ResearchMate is an evolving open-source project.

Current limitations include:

- Scanned PDFs requiring OCR are not currently supported.
- Retrieval uses keyword-based matching rather than semantic vector search.
- AI-generated responses require an optional external API.
- AI responses should always be checked against the original research paper.
- ResearchMate is a research assistance tool, not a replacement for critical scientific evaluation.

---

## 🔭 Future Improvements

Planned areas of development include:

- OCR support for scanned research papers.
- Improved semantic document retrieval.
- Advanced research paper comparison.
- Citation extraction and reference management.
- Improved literature review assistance.
- Additional research analysis tools.
- Better document organisation and export options.

Suggestions and contributions are welcome!

---

## 🤝 Contributing

ResearchMate is an open-source project, and contributions are welcome.

You can contribute by:

1. Reporting bugs.
2. Suggesting new features.
3. Improving documentation.
4. Improving retrieval performance.
5. Submitting code improvements.

### Contribution workflow

1. Fork this repository.
2. Create a new branch.
3. Make your changes.
4. Commit your improvements.
5. Submit a pull request.

Please describe your changes clearly when submitting a pull request.

---

## 📜 License

This project is distributed under the MIT License.

See the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Ashmal Chundanga**

Developer and creator of ResearchMate.

- GitHub: https://github.com/ashmalchundanga
- Project: https://github.com/ashmalchundanga/ResearchMate
- Live Application: https://researchmate-fub3.onrender.com/

---

## ⭐ Support ResearchMate

If ResearchMate helps you understand scientific literature or improves your research workflow:

- Give this repository a ⭐ Star.
- Share it with students and researchers.
- Report bugs and suggest improvements.
- Contribute to its development.

**Built to make scientific research more accessible.**

Thank you for supporting ResearchMate! 🔬
