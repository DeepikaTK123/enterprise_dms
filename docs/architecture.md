# Architecture Overview

## Design Principles

The system follows **Clean Architecture** with clear separation of concerns:

```
API Layer (Routes) → Service Layer → Repository Layer → Database
```

- **Routes** handle HTTP concerns only (validation, status codes, auth deps)
- **Services** contain business logic and orchestration
- **Repositories** encapsulate database queries
- **Models** define the persistence schema

## Phase 1: Authentication & Identity

### Why This Feature First

Every subsequent feature (documents, sharing, audit logs, AI processing) requires authenticated users with role-based permissions. Building auth first establishes the security foundation.

### Architecture

```
Client
  │
  ▼
FastAPI Router (auth.py, users.py)
  │
  ▼
AuthService / UserService
  │
  ├── UserRepository
  ├── RoleRepository
  └── RefreshTokenRepository
  │
  ▼
PostgreSQL (users, roles, refresh_tokens)
```

**Token Strategy:**
- **Access tokens** are short-lived JWTs (30 min) — stateless, validated without DB lookup
- **Refresh tokens** are opaque, stored hashed in DB — enables revocation and rotation

### Database Schema

#### `roles`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID | PK |
| name | VARCHAR(50) | Unique: admin, hr, finance, legal, employee |
| description | TEXT | Human-readable |
| created_at, updated_at | TIMESTAMPTZ | Audit timestamps |

#### `users`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID | PK |
| email | VARCHAR(255) | Unique, indexed |
| hashed_password | VARCHAR(255) | bcrypt |
| full_name | VARCHAR(255) | Display name |
| is_active | BOOLEAN | Account status |
| is_verified | BOOLEAN | Email verification flag |
| role_id | UUID | FK → roles |
| deleted_at | TIMESTAMPTZ | Soft delete |
| created_at, updated_at | TIMESTAMPTZ | Audit timestamps |

#### `refresh_tokens`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID | PK |
| user_id | UUID | FK → users (CASCADE) |
| token_hash | VARCHAR(64) | SHA-256 of token |
| expires_at | TIMESTAMPTZ | 7-day default |
| revoked_at | TIMESTAMPTZ | Null = active |
| user_agent, ip_address | TEXT/VARCHAR | Session metadata |

**Schema Decisions:**
- UUIDs for all PKs — safe for distributed systems, no enumeration attacks
- Soft deletes on users — preserves audit trail integrity
- Refresh tokens stored hashed — DB breach doesn't expose active sessions
- `RESTRICT` on role FK — prevents deleting roles with assigned users

### API Design

RESTful endpoints under `/api/v1`. OpenAPI auto-generated at `/docs`.

- Registration is a **bootstrap-only** endpoint (disabled after first user)
- Admin manages users via CRUD endpoints
- Token refresh rotates refresh tokens (old token revoked on use)

### Security

- bcrypt password hashing
- JWT with typed claims (`type: access`)
- RBAC middleware (`require_roles`, `require_admin`)
- CORS restricted to configured origins
- Input validation via Pydantic
- SQL injection protection via SQLAlchemy parameterized queries
- Refresh token rotation prevents replay attacks

### Scalability

- Stateless API servers — horizontal scaling behind load balancer
- Async SQLAlchemy with connection pooling
- JWT access tokens avoid DB hit on every request
- Redis ready for token blocklist and rate limiting
- Celery worker infrastructure in place for async processing

## Phase 2: Document Management

### Feature

Upload, organize, version, download, and preview documents stored in S3 with metadata in PostgreSQL.

### Architecture

```
Client → FastAPI (documents.py)
       → DocumentService / FolderService
       → Repositories → PostgreSQL
       → StorageBackend (S3 / Local) → AWS S3 or MinIO
```

**Storage abstraction:** `StorageBackend` interface with `S3StorageBackend` (production) and `LocalStorageBackend` (tests/dev). S3 keys follow `users/{user_id}/documents/{doc_id}/v{N}/{filename}`.

**Versioning:** Each upload creates a `document_versions` row. `documents.current_version_id` points to the latest. Old versions are retained for history.

### Security

- Owner-based access; admins can access all documents
- File type whitelist (extension + MIME validation)
- Max upload size enforced
- Presigned URLs expire after 300s (configurable)
- Filename sanitization before S3 key generation
- SHA-256 checksum stored for future duplicate detection

### Scalability

- Files in S3 — API servers remain stateless
- Presigned URLs offload download traffic to S3
- Direct stream endpoint (`/content`) for environments without presigned URL support
- Version immutability — safe for concurrent reads

## Phase 3: Search, Sharing, Favorites & Audit

### Feature

Cross-cutting capabilities that make the DMS usable at enterprise scale: find documents, collaborate via sharing, bookmark favorites, and maintain an audit trail.

### Architecture

```
SearchService → SearchRepository (keyword / tsvector / cosine similarity)
ShareService  → ShareRepository + extended access.py
FavoriteService → FavoriteRepository
AuditService  → AuditLogRepository (append-only, called from services)
EmbeddingProvider → OpenAI API or Mock (provider-agnostic)
```

### Database Additions

| Table | Purpose |
|-------|---------|
| `document_shares` | User-to-user sharing with permissions |
| `favorites` | User bookmarks |
| `audit_logs` | Append-only activity trail |
| `document_embeddings` | Vector embeddings for semantic search |
| `documents.search_vector` | PostgreSQL generated tsvector column |

### Security

- Share permissions: `view` < `download` < `edit`
- Expiring shares supported via `expires_at`
- Audit logs never expose secrets; failures logged but don't block operations
- Search respects ownership + active shares

## Upcoming Phases

| Phase | Feature |
|-------|---------|
| 4 | AI: OCR, classification, tags, summaries |
| 5 | RAG chat, duplicate detection |
| 6 | React frontend |
| 7 | Notifications, reports |

## Technology Decisions

| Choice | Rationale |
|--------|-----------|
| FastAPI | Async-native, auto OpenAPI, high performance |
| SQLAlchemy 2.0 | Mature ORM, async support, migration tooling |
| pgvector | Native vector search in PostgreSQL (for semantic search) |
| Repository pattern | Testable data layer, swappable persistence |
| Celery + RabbitMQ | Reliable async task processing at scale |
