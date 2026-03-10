"""VPC Topology API 服务"""
from dotenv import load_dotenv
load_dotenv()  # 加载 .env 文件

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import router
from .api.workspace_routes import router as workspace_router
from .api.export_routes import router as export_router
from .api.alarm_routes import router as alarm_router
from .api.config_routes import router as config_router
from .api.case_routes import router as case_router
from .api.billing_routes import router as billing_router
from .api.auth_routes import router as auth_router
from .api.investigation_routes import router as investigation_router
from .api.health_routes import router as health_router
from .api.dashboard_routes import router as dashboard_router

app = FastAPI(
    title="VPC Topology API",
    description="收集和展示 AWS VPC 网络拓扑",
    version="0.1.0"
)

# CORS 配置 - 允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(workspace_router)
app.include_router(export_router)
app.include_router(alarm_router)
app.include_router(config_router)
app.include_router(case_router)
app.include_router(billing_router)
app.include_router(auth_router)
app.include_router(investigation_router)
app.include_router(health_router)
app.include_router(dashboard_router)


@app.get("/health")
def health_check():
    """健康检查"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
