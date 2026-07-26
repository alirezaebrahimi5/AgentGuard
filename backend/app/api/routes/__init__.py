from fastapi import APIRouter

from app.api.routes import (
    admin,
    agents,
    ai,
    analytics,
    audit,
    auth,
    billing,
    health,
    notifications,
    platform,
    platform_auth,
    policies,
    replay,
    runs,
    sdk,
    workspace,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
# Login first: it is the one /platform path that must not require a console session.
api_router.include_router(
    platform_auth.router, prefix="/platform/auth", tags=["platform-auth"]
)
api_router.include_router(platform.router, prefix="/platform", tags=["platform"])
api_router.include_router(workspace.router, prefix="/workspace", tags=["workspace"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(runs.router, prefix="/runs", tags=["runs"])
api_router.include_router(policies.router, prefix="/policies", tags=["policies"])
api_router.include_router(replay.router, prefix="/replay", tags=["replay"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit"])
api_router.include_router(billing.router, prefix="/billing", tags=["billing"])
api_router.include_router(sdk.router, prefix="/sdk", tags=["sdk"])
