from fastapi import APIRouter

from app.api.routes import (
    admin,
    agents,
    analytics,
    audit,
    auth,
    billing,
    health,
    notifications,
    policies,
    replay,
    runs,
    workspace,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(workspace.router, prefix="/workspace", tags=["workspace"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(runs.router, prefix="/runs", tags=["runs"])
api_router.include_router(policies.router, prefix="/policies", tags=["policies"])
api_router.include_router(replay.router, prefix="/replay", tags=["replay"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
api_router.include_router(billing.router, prefix="/billing", tags=["billing"])
