"""工作空间 API 路由"""
import os
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from ..collectors import VpcCollector
from ..models.workspace import Workspace, Snapshot, SnapshotDiff

# 根据环境变量选择存储后端
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "file")  # file 或 dynamodb
DYNAMODB_REGION = os.getenv("DYNAMODB_REGION", "cn-north-1")

if STORAGE_BACKEND == "dynamodb":
    from ..services.dynamodb_service import DynamoDBService
    service = DynamoDBService(region=DYNAMODB_REGION)
else:
    from ..services.workspace_service import WorkspaceService
    service = WorkspaceService()

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


class CreateWorkspaceRequest(BaseModel):
    name: str
    region: str = "cn-north-1"
    description: Optional[str] = None
    vpc_ids: Optional[list[str]] = None


class UpdateWorkspaceRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    vpc_ids: Optional[list[str]] = None


class CreateSnapshotRequest(BaseModel):
    vpc_id: str
    name: Optional[str] = None
    description: Optional[str] = None


# ========== 工作空间 ==========

@router.get("")
def list_workspaces():
    """列出所有工作空间"""
    workspaces = service.list_workspaces()
    return {"workspaces": [w.model_dump(mode="json") for w in workspaces]}


@router.post("")
def create_workspace(req: CreateWorkspaceRequest):
    """创建工作空间"""
    workspace = service.create_workspace(
        name=req.name,
        region=req.region,
        description=req.description,
        vpc_ids=req.vpc_ids
    )
    return workspace.model_dump(mode="json")


@router.get("/{workspace_id}")
def get_workspace(workspace_id: str):
    """获取工作空间详情"""
    workspace = service.get_workspace(workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="工作空间不存在")
    return workspace.model_dump(mode="json")


@router.put("/{workspace_id}")
def update_workspace(workspace_id: str, req: UpdateWorkspaceRequest):
    """更新工作空间"""
    workspace = service.update_workspace(
        workspace_id=workspace_id,
        name=req.name,
        description=req.description,
        vpc_ids=req.vpc_ids
    )
    if not workspace:
        raise HTTPException(status_code=404, detail="工作空间不存在")
    return workspace.model_dump(mode="json")


@router.delete("/{workspace_id}")
def delete_workspace(workspace_id: str):
    """删除工作空间"""
    if service.delete_workspace(workspace_id):
        return {"success": True}
    raise HTTPException(status_code=404, detail="工作空间不存在")

# ========== 快照 ==========

@router.get("/{workspace_id}/snapshots")
def list_snapshots(workspace_id: str):
    """列出工作空间的快照"""
    workspace = service.get_workspace(workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="工作空间不存在")
    snapshots = service.list_snapshots(workspace_id)
    # 返回时不包含完整拓扑数据，减少传输量
    return {
        "snapshots": [{
            "id": s.id,
            "name": s.name,
            "vpc_id": s.vpc_id,
            "region": s.region,
            "created_at": s.created_at.isoformat(),
            "description": s.description,
            "node_count": len(s.topology.nodes),
            "edge_count": len(s.topology.edges)
        } for s in snapshots]
    }


@router.post("/{workspace_id}/snapshots")
def create_snapshot(workspace_id: str, req: CreateSnapshotRequest):
    """创建快照 - 收集当前 VPC 拓扑并保存"""
    workspace = service.get_workspace(workspace_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="工作空间不存在")
    
    try:
        collector = VpcCollector(region=workspace.region)
        topology = collector.collect_topology(req.vpc_id)
        
        snapshot = service.create_snapshot(
            workspace_id=workspace_id,
            vpc_id=req.vpc_id,
            region=workspace.region,
            topology=topology,
            name=req.name,
            description=req.description
        )
        
        return {
            "id": snapshot.id,
            "name": snapshot.name,
            "vpc_id": snapshot.vpc_id,
            "created_at": snapshot.created_at.isoformat(),
            "node_count": len(topology.nodes),
            "edge_count": len(topology.edges)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{workspace_id}/snapshots/{snapshot_id}")
def get_snapshot(workspace_id: str, snapshot_id: str):
    """获取快照详情（包含完整拓扑）"""
    snapshot = service.get_snapshot(snapshot_id, workspace_id)
    if not snapshot:
        raise HTTPException(status_code=404, detail="快照不存在")
    return snapshot.model_dump(mode="json")


@router.delete("/{workspace_id}/snapshots/{snapshot_id}")
def delete_snapshot(workspace_id: str, snapshot_id: str):
    """删除快照"""
    snapshot = service.get_snapshot(snapshot_id, workspace_id)
    if not snapshot:
        raise HTTPException(status_code=404, detail="快照不存在")
    service.delete_snapshot(snapshot_id, workspace_id)
    return {"success": True}


# ========== 快照对比 ==========

@router.get("/{workspace_id}/compare")
def compare_snapshots(
    workspace_id: str,
    snapshot_a: str = Query(..., description="基准快照 ID"),
    snapshot_b: str = Query(..., description="对比快照 ID")
):
    """对比两个快照的变更"""
    diff = service.compare_snapshots(workspace_id, snapshot_a, snapshot_b)
    if not diff:
        raise HTTPException(status_code=404, detail="快照不存在")
    return diff.model_dump(mode="json")
