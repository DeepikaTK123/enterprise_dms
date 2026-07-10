# Database Schema

## Entity Relationship

```
roles (1) ──────< users (1) ──────< refresh_tokens
                    │
                    ├──────< folders (self-referencing hierarchy)
                    │            │
                    └──────< documents >────── document_versions
```

## Tables

### roles / users / refresh_tokens

See Phase 1 documentation. Authentication and identity tables.

### folders

Hierarchical folder structure owned by users.

| Column | Type | Notes |
|--------|------|-------|
| id | UUID | PK |
| name | VARCHAR(255) | Folder name |
| description | TEXT | Optional |
| parent_id | UUID | FK → folders (nullable for root) |
| owner_id | UUID | FK → users |
| deleted_at | TIMESTAMPTZ | Soft delete |

**Indexes:** `parent_id`, `owner_id`, partial unique on `(owner_id, parent_id, name)` where not deleted

### documents

Logical document entity; file content lives in versions + S3.

| Column | Type | Notes |
|--------|------|-------|
| id | UUID | PK |
| title | VARCHAR(255) | Display title |
| description | TEXT | Optional |
| status | VARCHAR(20) | active, processing, archived |
| folder_id | UUID | FK → folders (nullable) |
| owner_id | UUID | FK → users |
| current_version_id | UUID | FK → document_versions |
| deleted_at | TIMESTAMPTZ | Soft delete |

**Indexes:** `title`, `status`, `folder_id`, `owner_id`

### document_versions

Immutable version history per document.

| Column | Type | Notes |
|--------|------|-------|
| id | UUID | PK |
| document_id | UUID | FK → documents |
| version_number | INT | Sequential per document |
| s3_key | VARCHAR(1024) | Unique storage key |
| file_name | VARCHAR(255) | Sanitized filename |
| original_file_name | VARCHAR(255) | Original upload name |
| mime_type | VARCHAR(127) | Content type |
| file_size_bytes | BIGINT | Size |
| checksum_sha256 | VARCHAR(64) | For duplicate detection |
| change_notes | TEXT | Version notes |
| uploaded_by | UUID | FK → users |

**Constraints:** unique `(document_id, version_number)`, unique `s3_key`

## Planned Tables

- `document_shares` — sharing permissions
- `document_embeddings` — pgvector embeddings for semantic search
- `audit_logs` — user activity tracking
- `favorites` — user favorites
- `tags` / `document_tags` — tagging system

## Migration Commands

```bash
cd backend
alembic upgrade head
alembic downgrade -1
```
