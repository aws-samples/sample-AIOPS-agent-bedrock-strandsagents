"""工作空间服务 - 管理工作空间和快照"""
import json
import os
import uuid
from datetime import datetime
from typing import Optional
from ..models.workspace import Workspace, Snapshot, SnapshotDiff, ResourceChange
from ..models.topology import VpcTopology

DATA_DIR = os.path.join(os.path.dirname(__file__), "../../data")


class WorkspaceService:
    """工作空间和快照管理"""
    
    def __init__(self):
        self.workspaces_dir = os.path.join(DATA_DIR, "workspaces")
        self.snapshots_dir = os.path.join(DATA_DIR, "snapshots")
        os.makedirs(self.workspaces_dir, exist_ok=True)
        os.makedirs(self.snapshots_dir, exist_ok=True)
    
    # ========== 工作空间管理 ==========
    
    def list_workspaces(self) -> list[Workspace]:
        """列出所有工作空间"""
        workspaces = []
        for filename in os.listdir(self.workspaces_dir):
            if filename.endswith(".json"):
                ws = self._load_workspace(filename[:-5])
                if ws:
                    workspaces.append(ws)
        return sorted(workspaces, key=lambda w: w.created_at, reverse=True)
    
    def get_workspace(self, workspace_id: str) -> Optional[Workspace]:
        """获取工作空间"""
        return self._load_workspace(workspace_id)
    
    def create_workspace(self, name: str, region: str = "cn-north-1", 
                         description: str = None, vpc_ids: list[str] = None) -> Workspace:
        """创建工作空间"""
        workspace = Workspace(
            id=str(uuid.uuid4())[:8],
            name=name,
            description=description,
            region=region,
            vpc_ids=vpc_ids or []
        )
        self._save_workspace(workspace)
        return workspace
    
    def update_workspace(self, workspace_id: str, name: str = None, 
                         description: str = None, vpc_ids: list[str] = None) -> Optional[Workspace]:
        """更新工作空间"""
        workspace = self._load_workspace(workspace_id)
        if not workspace:
            return None
        if name:
            workspace.name = name
        if description is not None:
            workspace.description = description
        if vpc_ids is not None:
            workspace.vpc_ids = vpc_ids
        workspace.updated_at = datetime.now()
        self._save_workspace(workspace)
        return workspace
    
    def delete_workspace(self, workspace_id: str) -> bool:
        """删除工作空间及其快照"""
        filepath = os.path.join(self.workspaces_dir, f"{workspace_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)
            # 删除关联的快照
            for snap in self.list_snapshots(workspace_id):
                self.delete_snapshot(snap.id)
            return True
        return False

    # ========== 快照管理 ==========
    
    def list_snapshots(self, workspace_id: str = None) -> list[Snapshot]:
        """列出快照"""
        snapshots = []
        for filename in os.listdir(self.snapshots_dir):
            if filename.endswith(".json"):
                snap = self._load_snapshot(filename[:-5])
                if snap:
                    if workspace_id is None or snap.workspace_id == workspace_id:
                        snapshots.append(snap)
        return sorted(snapshots, key=lambda s: s.created_at, reverse=True)
    
    def get_snapshot(self, snapshot_id: str, workspace_id: str = None) -> Optional[Snapshot]:
        """获取快照"""
        return self._load_snapshot(snapshot_id)
    
    def create_snapshot(self, workspace_id: str, vpc_id: str, region: str,
                        topology: VpcTopology, name: str = None, 
                        description: str = None) -> Snapshot:
        """创建快照"""
        snapshot = Snapshot(
            id=str(uuid.uuid4())[:8],
            name=name or f"快照 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            workspace_id=workspace_id,
            vpc_id=vpc_id,
            region=region,
            topology=topology,
            description=description
        )
        self._save_snapshot(snapshot)
        return snapshot
    
    def delete_snapshot(self, snapshot_id: str, workspace_id: str = None) -> bool:
        """删除快照"""
        filepath = os.path.join(self.snapshots_dir, f"{snapshot_id}.json")
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False
    
    # ========== 快照对比 ==========
    
    def compare_snapshots(self, workspace_id: str, snapshot_a_id: str, snapshot_b_id: str) -> Optional[SnapshotDiff]:
        """对比两个快照"""
        snap_a = self._load_snapshot(snapshot_a_id)
        snap_b = self._load_snapshot(snapshot_b_id)
        if not snap_a or not snap_b:
            return None
        
        nodes_a = {n.id: n for n in snap_a.topology.nodes}
        nodes_b = {n.id: n for n in snap_b.topology.nodes}
        
        added = []
        removed = []
        modified = []
        
        # 找出新增的资源
        for node_id, node in nodes_b.items():
            if node_id not in nodes_a:
                added.append(ResourceChange(
                    resource_id=node_id,
                    resource_type=node.type,
                    resource_name=node.name,
                    change_type="added",
                    new_properties=node.properties
                ))
        
        # 找出删除的资源
        for node_id, node in nodes_a.items():
            if node_id not in nodes_b:
                removed.append(ResourceChange(
                    resource_id=node_id,
                    resource_type=node.type,
                    resource_name=node.name,
                    change_type="removed",
                    old_properties=node.properties
                ))
        
        # 找出修改的资源
        for node_id, node_a in nodes_a.items():
            if node_id in nodes_b:
                node_b = nodes_b[node_id]
                if node_a.properties != node_b.properties or node_a.name != node_b.name:
                    modified.append(ResourceChange(
                        resource_id=node_id,
                        resource_type=node_a.type,
                        resource_name=node_b.name,
                        change_type="modified",
                        old_properties=node_a.properties,
                        new_properties=node_b.properties
                    ))
        
        # 统计
        summary = {
            "total_added": len(added),
            "total_removed": len(removed),
            "total_modified": len(modified),
            "by_type": {}
        }
        for change in added + removed + modified:
            t = change.resource_type
            if t not in summary["by_type"]:
                summary["by_type"][t] = {"added": 0, "removed": 0, "modified": 0}
            summary["by_type"][t][change.change_type] += 1
        
        return SnapshotDiff(
            snapshot_a_id=snapshot_a_id,
            snapshot_b_id=snapshot_b_id,
            snapshot_a_name=snap_a.name,
            snapshot_b_name=snap_b.name,
            added=added,
            removed=removed,
            modified=modified,
            summary=summary
        )

    # ========== 内部方法 ==========
    
    def _save_workspace(self, workspace: Workspace):
        filepath = os.path.join(self.workspaces_dir, f"{workspace.id}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(workspace.model_dump(mode="json"), f, ensure_ascii=False, indent=2, default=str)
    
    def _load_workspace(self, workspace_id: str) -> Optional[Workspace]:
        filepath = os.path.join(self.workspaces_dir, f"{workspace_id}.json")
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                return Workspace(**data)
        return None
    
    def _save_snapshot(self, snapshot: Snapshot):
        filepath = os.path.join(self.snapshots_dir, f"{snapshot.id}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(snapshot.model_dump(mode="json"), f, ensure_ascii=False, indent=2, default=str)
    
    def _load_snapshot(self, snapshot_id: str) -> Optional[Snapshot]:
        filepath = os.path.join(self.snapshots_dir, f"{snapshot_id}.json")
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                return Snapshot(**data)
        return None
