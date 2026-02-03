"""导出 API 路由"""
import os
import tempfile
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from ..collectors import VpcCollector
from ..services.export_service import ExportService
from ..models.topology import VpcTopology

# 存储后端配置
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "file")
DYNAMODB_REGION = os.getenv("DYNAMODB_REGION", "cn-north-1")

if STORAGE_BACKEND == "dynamodb":
    from ..services.dynamodb_service import DynamoDBService
    workspace_service = DynamoDBService(region=DYNAMODB_REGION)
else:
    from ..services.workspace_service import WorkspaceService
    workspace_service = WorkspaceService()

router = APIRouter(prefix="/api/v1/export", tags=["export"])


class ExportToS3Request(BaseModel):
    bucket: str
    prefix: str = "vpc-topology"


# ========== 实时拓扑导出 ==========

@router.get("/live/{vpc_id}/download")
def download_live_diagram(
    vpc_id: str,
    region: str = Query(default="cn-north-1")
):
    """下载实时拓扑架构图 PNG"""
    try:
        collector = VpcCollector(region=region)
        topology = collector.collect_topology(vpc_id)
        
        export_service = ExportService(region=region)
        image_path = export_service.generate_diagram(topology)
        
        return FileResponse(
            image_path,
            media_type="image/png",
            filename=f"{vpc_id}_topology.png"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/live/{vpc_id}/s3")
def export_live_to_s3(
    vpc_id: str,
    req: ExportToS3Request,
    region: str = Query(default="cn-north-1")
):
    """导出实时拓扑到 S3"""
    try:
        collector = VpcCollector(region=region)
        topology = collector.collect_topology(vpc_id)
        
        export_service = ExportService(region=region)
        result = export_service.export_to_s3(
            topology=topology,
            bucket=req.bucket,
            prefix=req.prefix
        )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== 快照导出 ==========

@router.get("/snapshot/{workspace_id}/{snapshot_id}/download")
def download_snapshot_diagram(workspace_id: str, snapshot_id: str):
    """下载快照架构图 PNG"""
    try:
        snapshot = workspace_service.get_snapshot(snapshot_id, workspace_id)
        if not snapshot:
            raise HTTPException(status_code=404, detail="快照不存在")
        
        export_service = ExportService(region=snapshot.region)
        image_path = export_service.generate_diagram(snapshot.topology)
        
        return FileResponse(
            image_path,
            media_type="image/png",
            filename=f"snapshot_{snapshot_id}.png"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/snapshot/{workspace_id}/{snapshot_id}/s3")
def export_snapshot_to_s3(
    workspace_id: str,
    snapshot_id: str,
    req: ExportToS3Request
):
    """导出快照到 S3"""
    try:
        snapshot = workspace_service.get_snapshot(snapshot_id, workspace_id)
        if not snapshot:
            raise HTTPException(status_code=404, detail="快照不存在")
        
        export_service = ExportService(region=snapshot.region)
        result = export_service.export_to_s3(
            topology=snapshot.topology,
            bucket=req.bucket,
            prefix=req.prefix,
            workspace_id=workspace_id,
            snapshot_id=snapshot_id
        )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ========== 列出导出历史 ==========

@router.get("/buckets")
def list_s3_buckets(region: str = Query(default="cn-north-1")):
    """列出可用的 S3 存储桶"""
    try:
        export_service = ExportService(region=region)
        buckets = export_service.list_buckets()
        return {"buckets": buckets}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history")
def list_export_history(
    bucket: str = Query(...),
    prefix: str = Query(default="vpc-topology"),
    vpc_id: str = Query(default=None),
    workspace_id: str = Query(default=None),
    region: str = Query(default="cn-north-1")
):
    """列出 S3 中的导出历史"""
    try:
        export_service = ExportService(region=region)
        exports = export_service.list_exports(
            bucket=bucket,
            prefix=prefix,
            vpc_id=vpc_id,
            workspace_id=workspace_id
        )
        return {"exports": exports}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
