# Enterprise Document Management System (DMS)

AI-powered enterprise Document Management System with a **React** frontend, **FastAPI** backend, **PostgreSQL**, file storage, search, sharing, and AI document intelligence.

![Stack](https://img.shields.io/badge/React-19-61DAFB)
![Stack](https://img.shields.io/badge/FastAPI-Python-009688)
![Stack](https://img.shields.io/badge/PostgreSQL-16-336791)

---

## Features

| Area | What you can do |
|------|-----------------|
| **Authentication** | Login, JWT tokens, role-based access (Admin, HR, Finance, Legal, Employee) |
| **Documents** | Upload, preview (PDF/images/text), download, versions, delete, restore from trash |
| **Folders** | Create folders & subfolders, upload files into the correct folder |
| **Dashboard** | Live stats, recent documents, categories, storage chart, activity feed |
| **Search** | Keyword, full-text, and semantic document search |
| **Sharing** | Share documents with other users (view/download/edit) |
| **Favorites & Recent** | Bookmark and quickly access documents |
| **AI** | Summary, tags, classification, entity extraction, RAG chat, duplicate detection |
| **Admin** | User management, roles, audit logs |
| **Notifications** | In-app notification center |

---

## Project Structure

```
Document Management System/
├── frontend/          React + TypeScript + MUI (Vite)
├── backend/           FastAPI + SQLAlchemy + Alembic
├── docs/              Architecture & database docs
├── k8s/               Kubernetes manifests
├── docker-compose.yml Full stack (Postgres, Redis, RabbitMQ, MinIO)
├── .env.example       Environment template (copy to .env)
└── README.md          This file
```

---

## Prerequisites

- **Docker Desktop** (recommended for full stack), OR
- **Python 3.12+**, **Node.js 20+**, **PostgreSQL 14+** for local development

---

## Quick Start (Docker — recommended)

### 1. Clone and configure

```bash
git clone https://github.com/YOUR_USERNAME/enterprise-dms.git
cd enterprise-dms

cp .env.example .env
```

Edit `.env` and set a strong `SECRET_KEY` (at least 32 characters).

For Docker, use these settings in `.env`:

```env
DATABASE_URL=postgresql+asyncpg://dms:dms_password@postgres:5432/dms
STORAGE_BACKEND=s3
S3_ENDPOINT_URL=http://minio:9000
```

### 2. Start everything

```bash
docker compose up --build
```

### 3. Open the app

| Service | URL |
|---------|-----|
| **Website (Frontend)** | http://localhost:3000 |
| **API Docs (Swagger)** | http://localhost:8000/docs |
| **MinIO Console** | http://localhost:9001 |
| **RabbitMQ Management** | http://localhost:15672 |

### 4. Default login

| Email | Password | Role |
|-------|----------|------|
| `admin@example.com` | `AdminPass123!` | Admin |

The admin user is created automatically on first startup in development.

---

## Local Development (without full Docker)

Use this when developing on your Mac with local Postgres.

### 1. Environment

```bash
cp .env.example .env
```

For local dev without MinIO, use:

```env
DATABASE_URL=postgresql+asyncpg://YOUR_USER@localhost:5432/dms
STORAGE_BACKEND=local
LOCAL_STORAGE_PATH=/tmp/dms-storage
```

Create the database:

```bash
createdb dms
```

### 2. Backend (Terminal 1)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

alembic upgrade head
python -m scripts.seed_admin

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend (Terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

---

## How to Use the Application

### Login

1. Open the website
2. Sign in with `admin@example.com` / `AdminPass123!`
3. The sidebar and top bar show **your logged-in name and role**

### Upload a document

1. Go to **Documents** → **Upload Document**
2. Choose a file (PDF, Word, Excel, images, `.txt`, `.csv`)
3. Click **Upload & Save**
4. The file appears in the documents list

### Preview a document

1. Go to **Documents**
2. Click the **eye icon** on any row
3. PDFs, images, and text files preview inline in a dialog

### Folders & subfolders

1. Go to **Folders**
2. Click **New Folder** to create a folder
3. Click a folder to open it
4. Inside a subfolder, click **Upload Here** — the file is saved in that subfolder only
5. Use **Back** to return to the parent folder

### Create other users (Admin only)

1. Log in as **admin**
2. Go to **Users** → **Add User**
3. Fill name, email, password (min 8 chars), and role (HR, Employee, etc.)
4. Log out and log in as the new user to test their view

> Non-admin users only see **their own** documents and folders (unless a document is shared with them).

### Dashboard

The dashboard shows **live data** from your database:

- Total documents, folders, tags, storage used
- Recent documents with owner and category
- AI insights (duplicates, unclassified, large files)
- Activity feed from audit logs

### AI features

1. Open a document → **AI Analysis** tab → **Run AI Analysis**
2. Or use sidebar: **AI Chat**, **AI Summary**, **AI Tags**, etc.
3. Set `OPENAI_API_KEY` in `.env` for real AI; without it, mock AI is used for development

### Search

Use the top search bar or go to **Search** in the sidebar.

### Share documents

1. Open a document
2. Click **Share**
3. Select a user and permission level

---

## User Roles

| Role | Access |
|------|--------|
| **Admin** | Full access — all documents, user management, audit logs |
| **HR** | Standard user — own documents & folders |
| **Finance** | Standard user — own documents & folders |
| **Legal** | Standard user — own documents & folders |
| **Employee** | Standard user — own documents & folders |

---

## API Reference

Interactive docs: **http://localhost:8000/docs**

Main endpoints:

```
POST   /api/v1/auth/login
GET    /api/v1/auth/me
GET    /api/v1/documents
POST   /api/v1/documents/upload
GET    /api/v1/documents/{id}/content
GET    /api/v1/folders
POST   /api/v1/folders
GET    /api/v1/dashboard/stats
GET    /api/v1/search/documents
POST   /api/v1/users          (admin only)
GET    /api/v1/audit-logs     (admin only)
```

---

## Environment Variables

Copy `.env.example` to `.env`. Key settings:

| Variable | Description |
|----------|-------------|
| `SECRET_KEY` | JWT signing key (min 32 chars) — **required** |
| `DATABASE_URL` | PostgreSQL connection string |
| `STORAGE_BACKEND` | `local` (dev) or `s3` (Docker/MinIO) |
| `LOCAL_STORAGE_PATH` | Folder for local file storage |
| `OPENAI_API_KEY` | Optional — enables real AI features |
| `ALLOWED_ORIGINS` | Frontend URLs for CORS |

> **Never commit `.env`** — it is in `.gitignore`. Only `.env.example` is pushed to GitHub.

---

## Testing

```bash
# Backend tests
cd backend
source .venv/bin/activate
pytest

# Frontend build check
cd frontend
npm run build
```

---

## Push to GitHub

If you are setting this up on a new machine after cloning, skip to **Clone**. To publish this project:

### First time — publish to GitHub

```bash
# 1. Create an empty repo on GitHub (no README, no .gitignore)

# 2. From the project folder:
cd "/path/to/Document Management System"

git init
git add .
git commit -m "Initial commit: Enterprise DMS full stack application"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

Use a **Personal Access Token** as your password when GitHub prompts for credentials.

### After making changes

```bash
git add .
git commit -m "Describe your changes"
git push
```

---

## Deployment

| Method | Command |
|--------|---------|
| Docker Compose | `docker compose up --build -d` |
| Kubernetes | Apply manifests in `k8s/` (configure secrets first) |
| CI | GitHub Actions runs on push (see `.github/workflows/`) |

---

## Documentation

- [Architecture](docs/architecture.md)
- [Database Schema](docs/database-schema.md)

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Login fails | Ensure backend is running on port 8000 and database is up |
| Upload hangs | Restart backend; use `STORAGE_BACKEND=local` without Docker |
| Upload goes to wrong folder | Open the subfolder first, then click **Upload Here** |
| Dashboard shows zeros | Upload documents first; data is live from your DB |
| Can't create users | Must be logged in as **admin** |
| Preview not working | PDF, images, and text are supported; Word/Excel show download only |

---

## License

Proprietary — internal enterprise use.
