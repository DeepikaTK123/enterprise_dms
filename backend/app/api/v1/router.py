from fastapi import APIRouter

from app.api.v1 import ai, auth, dashboard, documents, health, roles, search, users

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(roles.router, prefix="/roles", tags=["Roles"])
api_router.include_router(dashboard.router, tags=["Dashboard"])
api_router.include_router(documents.router, tags=["Documents & Folders"])
api_router.include_router(search.router, tags=["Search, Sharing & Audit"])
api_router.include_router(ai.router, tags=["AI, Notifications & Recent"])
