# Shop

A small online store: a product list, a cart, and a checkout with a fake payment step. No real money moves, ever.

This repository is your copy of the project used throughout the DevOps track. Each course adds a layer around it: version control first, then a pipeline, containers, a cluster, the cloud, and monitoring.

## In Course 1 (Git)

You only work with the text files here — `pricing.txt`, this `README.md`, and `ANSWERS.md`. You don't need to read, install, or run the app code yet; it's here because later courses build on it.

Before you start, run the one-time setup: **Actions ▸ Course setup ▸ Run workflow** (unit 1.2 walks you through it).

On Windows, run every command in **Git Bash** (installed with Git for Windows) — not PowerShell or Command Prompt.

This repository is **public**. Never put real passwords, keys, or personal data in it.

## What's here

| Path | What it is |
| --- | --- |
| `pricing.txt` | Product names and prices. The app reads it when it starts. |
| `shop/` | The shop itself, written in Python with FastAPI. |
| `tests/` | Automated tests for the app. |
| `ANSWERS.md` | Your written answers for the Course 1 assignment. |
| `requirements.txt` | The Python packages the app needs. |

## Running the app (optional, from Course 3)

Requires Python 3.14.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements-dev.txt
pytest                           # run the tests
uvicorn shop.main:app --reload    # then open http://127.0.0.1:8000/docs
```
