"""工作空间和快照数据模型"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from .topology import VpcTopology


class Snapshot(BaseModel):
    """拓扑快照"""
    id: str
    name: str
    workspace_id: str
    vpc_id: str
    region: str
    created_at: datetime = Field(default_factory=datetime.now)
    topology: VpcTopology
    description: Optional[str] = None


class Workspace(BaseModel):
    """Agent 工作空间"""
    id: str
    name: str
    description: Optional[str] = None
    region: str = "cn-north-1"
    vpc_ids: list[str] = []
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class ResourceChange(BaseModel):
    """资源变更"""
    resource_id: str
    resource_type: str
    resource_name: Optional[str]
    change_type: str  # added, removed, modified
    old_properties: Optional[dict] = None
    new_properties: Optional[dict] = None


class SnapshotDiff(BaseModel):
    """快照对比结果"""
    snapshot_a_id: str
    snapshot_b_id: str
    snapshot_a_name: str
    snapshot_b_name: str
    added: list[ResourceChange] = []
    removed: list[ResourceChange] = []
    modified: list[ResourceChange] = []
    summary: dict = {}
