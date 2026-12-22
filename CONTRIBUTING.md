# Contributing to ResearchMate

Thank you for your interest in contributing to ResearchMate!

ResearchMate is an open-source research assistant designed to help students and researchers understand, analyse, compare and organise scientific literature.

We welcome contributions from developers, students, researchers and anyone interested in improving the project.

## 1. Ways to Contribute

You can contribute by:

- Reporting bugs and technical issues.
- Suggesting new features.
- Improving the user interface.
- Improving PDF processing and text extraction.
- Improving research paper retrieval.
- Developing AI-powered research assistance.
- Improving documentation.
- Reviewing and testing existing features.

## 2. Project Structure

The currently deployed application is maintained inside:

`researchmate-v2/`

Important files include:

- `app.py` – FastAPI backend.
- `requirements.txt` – Python dependencies.
- `static/index.html` – Application interface.
- `static/styles.css` – Application styling.
- `static/app.js` – Frontend functionality.

Please avoid modifying duplicate root-level application files unless a maintainer specifically requests it.

## 3. Setting Up Locally

Requirements:

- Python 3.10 or newer.
- Git.
- A modern web browser.

Clone the repository:

```bash
git clone https://github.com/ashmalchundanga/ResearchMate.git
```

Enter the project directory:

```bash
cd ResearchMate/researchmate-v2
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the application:

```bash
uvicorn app:app --reload
```

Open the local application in your browser:

`http://127.0.0.1:8000`

## 4. Reporting Bugs

When reporting a bug, please include:

- A clear description of the problem.
- Steps to reproduce it.
- Expected behaviour.
- Actual behaviour.
- Screenshots or error messages, if available.

Please check existing issues before creating a new one.

## 5. Suggesting Features

Feature suggestions should explain:

- What problem the feature solves.
- How it would help researchers.
- How you imagine it working.

## 6. Pull Request Guidelines

Before submitting a pull request:

1. Explain what you changed.
2. Keep changes focused on a specific improvement.
3. Avoid introducing unnecessary dependencies.
4. Test your changes locally.
5. Include screenshots for significant interface changes.
6. Describe any known limitations.

Please do not include API keys, passwords, private credentials or confidential research data in commits.

## 7. Development Principles

ResearchMate aims to follow these principles:

- Open-source accessibility.
- Evidence-based research assistance.
- Transparent AI-generated responses.
- Reliable scientific paper references.
- User privacy and data protection.
- Maintainable and well-documented code.

## 8. Community

We appreciate every contribution, whether it is a bug report, documentation improvement, feature suggestion or code contribution.

Thank you for helping make ResearchMate better!
