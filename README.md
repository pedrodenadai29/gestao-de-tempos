# Industrial Time Study Management

[Português (Brasil)](README.pt-BR.md) · [Automated checks](https://github.com/pedrodenadai29/industrial-time-study-management/actions) · [Visual portfolio](https://github.com/pedrodenadai29/pedrodenadai29/blob/main/docs/portfolio-previews.md)

## Overview

Django application for industrial time studies, production routings, operation measurements, deviation analysis and configurable review cycles. The public version includes generic documentation and optional synthetic demonstration data.

## Features

- Plant, material, routing and operation registration.
- Measurements, steps, micro-steps, evidence and technical review.
- Coverage, recurring review cycles, time comparison and deviation analysis.
- Server-side plant authorization, general and restricted access profiles, local knowledge assistant and change audit.

## Visual demonstration

A screenshot is not included until the local Django environment and synthetic data setup can be safely verified.

## Technology stack

Python 3.12+ as documented, Django, SQLite, HTML, CSS and JavaScript. Compatible interpreter and package versions must be verified when installing dependencies.

## Installation and usage

Create and activate a virtual environment. Install requirements, copy `.env.example` to `.env` and set a unique `DJANGO_SECRET_KEY`.

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Open `http://127.0.0.1:8000`. Use `seed_demo_data` only in a local test environment after creating a demonstration user.

Documented test commands:

```bash
python manage.py check
python manage.py test
```

## Data, security and limitations

Keep real databases, spreadsheets, media, logs, backups, credentials and personal information out of Git. Use only synthetic data for demonstrations. Do not expose the development server or bypass plant-level authorization.

## Project documentation

[Project context](PROJECT_CONTEXT.md) · [Architecture](ARCHITECTURE.md) · [Changelog](CHANGELOG.md) · [File inventory](docs/ARQUIVOS.md) · [Security](SECURITY.md)

The original Portuguese documentation is preserved in [README.pt-BR.md](README.pt-BR.md), including additional configuration details and limitations.
