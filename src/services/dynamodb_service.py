"""DynamoDB 存储服务"""
import boto3
import json
import uuid
from datetime import datetime
from typing import Optional
from boto3.dynamodb.conditions import Key
from ..models.workspace import Workspace, Snapshot, SnapshotDiff, ResourceChange
from ..models.topology import VpcTopology

# 表名前缀，可通过环境变量配置
TABLE_PREFIX = "vpc-topology"


class DynamoDBService:
    """使用 DynamoDB 存储工作空间和快照"""
    
    def __init__(self, region: str = "cn-north-1"):
        self.dynamodb = boto3.resource("dynamodb", region_name=region)
        self.workspaces_table = self.dynamodb.Table(f"{TABLE_PREFIX}-workspaces")
        self.snapshots_table = self.dynamodb.Table(f"{TABLE_PREFIX}-snapshots")
    
    # ========== 工作空间管理 ==========
    
    def list_workspaces(self) -> list[Workspace]:
        """列出所有工作空间"""
        response = self.workspaces_table.scan()
        workspaces = []
        for item in response.get("Items", []):
            workspaces.append(self._item_to_workspace(item))
        return sorted(workspaces, key=lambda w: w.created_at, reverse=True)
    
    def get_workspace(self, workspace_id: str) -> Optional[Workspace]:
        """获取工作空间"""
        response = self.workspaces_table.get_item(Key={"id": workspace_id})
        item = response.get("Item")
        if item:
            return self._item_to_workspace(item)
        return None
    
    def create_workspace(self, name: str, region: str = "cn-north-1",
                         description: str = None, vpc_ids: list[str] = None) -> Workspace:
        """创建工作空间"""
        now = datetime.now().isoformat()
        workspace = Workspace(
            id=str(uuid.uuid4())[:8],
            name=name,
            description=description,
            region=region,
            vpc_ids=vpc_ids or [],
            created_at=now,
            updated_at=now
        )
        self.workspaces_table.put_item(Item=self._workspace_to_item(workspace))
        return workspace
    
    def update_workspace(self, workspace_id: str, name: str = None,
                         description: str = None, vpc_ids: list[str] = None) -> Optional[Workspace]:
        """更新工作空间"""
        workspace = self.get_workspace(workspace_id)
        if not workspace:
            return None
        
        update_expr = "SET updated_at = :updated_at"
        expr_values = {":updated_at": datetime.now().isoformat()}
        
        if name:
            update_expr += ", #n = :name"
            expr_values[":name"] = name
        if description is not None:
            update_expr += ", description = :desc"
            expr_values[":desc"] = description
        if vpc_ids is not None:
            update_expr += ", vpc_ids = :vpc_ids"
            expr_values[":vpc_ids"] = vpc_ids
        
        self.workspaces_table.update_item(
            Key={"id": workspace_id},
            UpdateExpression=update_expr,
            ExpressionAttributeValues=expr_values,
            ExpressionAttributeNames={"#n": "name"} if name else {}
        )
        return self.get_workspace(workspace_id)
    
    def delete_workspace(self, workspace_id: str) -> bool:
        """删除工作空间及其快照"""
        # 先删除所有快照
        snapshots = self.list_snapshots(workspace_id)
        for snap in snapshots:
            self.delete_snapshot(snap.id, workspace_id)
        # 删除工作空间
        self.workspaces_table.delete_item(Key={"id": workspace_id})
        return True

    # ========== 快照管理 ==========
    
    def list_snapshots(self, workspace_id: str) -> list[Snapshot]:
        """列出工作空间的快照"""
        response = self.snapshots_table.query(
            KeyConditionExpression=Key("workspace_id").eq(workspace_id),
            ScanIndexForward=False  # 按时间倒序
        )
        snapshots = []
        for item in response.get("Items", []):
            snapshots.append(self._item_to_snapshot(item))
        return snapshots
    
    def get_snapshot(self, snapshot_id: str, workspace_id: str) -> Optional[Snapshot]:
        """获取快照"""
        response = self.snapshots_table.get_item(
            Key={"workspace_id": workspace_id, "snapshot_id": snapshot_id}
        )
        item = response.get("Item")
        if item:
            return self._item_to_snapshot(item)
        return None
    
    def create_snapshot(self, workspace_id: str, vpc_id: str, region: str,
                        topology: VpcTopology, name: str = None,
                        description: str = None) -> Snapshot:
        """创建快照"""
        now = datetime.now()
        snapshot_id = f"{now.strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:4]}"
        
        snapshot = Snapshot(
            id=snapshot_id,
            name=name or f"快照 {now.strftime('%Y-%m-%d %H:%M')}",
            workspace_id=workspace_id,
            vpc_id=vpc_id,
            region=region,
            created_at=now,
            topology=topology,
            description=description
        )
        self.snapshots_table.put_item(Item=self._snapshot_to_item(snapshot))
        return snapshot
    
    def delete_snapshot(self, snapshot_id: str, workspace_id: str) -> bool:
        """删除快照"""
        self.snapshots_table.delete_item(
            Key={"workspace_id": workspace_id, "snapshot_id": snapshot_id}
        )
        return True
    
    # ========== 快照对比 ==========
    
    def compare_snapshots(self, workspace_id: str, snapshot_a_id: str, 
                          snapshot_b_id: str) -> Optional[SnapshotDiff]:
        """对比两个快照"""
        snap_a = self.get_snapshot(snapshot_a_id, workspace_id)
        snap_b = self.get_snapshot(snapshot_b_id, workspace_id)
        if not snap_a or not snap_b:
            return None
        
        nodes_a = {n.id: n for n in snap_a.topology.nodes}
        nodes_b = {n.id: n for n in snap_b.topology.nodes}
        
        added, removed, modified = [], [], []
        
        # 新增
        for node_id, node in nodes_b.items():
            if node_id not in nodes_a:
                added.append(ResourceChange(
                    resource_id=node_id, resource_type=node.type,
                    resource_name=node.name, change_type="added",
                    new_properties=node.properties
                ))
        
        # 删除
        for node_id, node in nodes_a.items():
            if node_id not in nodes_b:
                removed.append(ResourceChange(
                    resource_id=node_id, resource_type=node.type,
                    resource_name=node.name, change_type="removed",
                    old_properties=node.properties
                ))
        
        # 修改
        for node_id, node_a in nodes_a.items():
            if node_id in nodes_b:
                node_b = nodes_b[node_id]
                if node_a.properties != node_b.properties or node_a.name != node_b.name:
                    modified.append(ResourceChange(
                        resource_id=node_id, resource_type=node_a.type,
                        resource_name=node_b.name, change_type="modified",
                        old_properties=node_a.properties,
                        new_properties=node_b.properties
                    ))
        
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
            snapshot_a_id=snapshot_a_id, snapshot_b_id=snapshot_b_id,
            snapshot_a_name=snap_a.name, snapshot_b_name=snap_b.name,
            added=added, removed=removed, modified=modified, summary=summary
        )

    # ========== 数据转换 ==========
    
    def _workspace_to_item(self, ws: Workspace) -> dict:
        """Workspace 转 DynamoDB Item"""
        return {
            "id": ws.id,
            "name": ws.name,
            "description": ws.description or "",
            "region": ws.region,
            "vpc_ids": ws.vpc_ids,
            "created_at": ws.created_at.isoformat() if isinstance(ws.created_at, datetime) else ws.created_at,
            "updated_at": ws.updated_at.isoformat() if isinstance(ws.updated_at, datetime) else ws.updated_at
        }
    
    def _item_to_workspace(self, item: dict) -> Workspace:
        """DynamoDB Item 转 Workspace"""
        return Workspace(
            id=item["id"],
            name=item["name"],
            description=item.get("description") or None,
            region=item["region"],
            vpc_ids=item.get("vpc_ids", []),
            created_at=item["created_at"],
            updated_at=item["updated_at"]
        )
    
    def _snapshot_to_item(self, snap: Snapshot) -> dict:
        """Snapshot 转 DynamoDB Item"""
        return {
            "workspace_id": snap.workspace_id,
            "snapshot_id": snap.id,
            "name": snap.name,
            "vpc_id": snap.vpc_id,
            "region": snap.region,
            "created_at": snap.created_at.isoformat() if isinstance(snap.created_at, datetime) else snap.created_at,
            "description": snap.description or "",
            "topology": json.loads(snap.topology.model_dump_json())
        }
    
    def _item_to_snapshot(self, item: dict) -> Snapshot:
        """DynamoDB Item 转 Snapshot"""
        return Snapshot(
            id=item["snapshot_id"],
            name=item["name"],
            workspace_id=item["workspace_id"],
            vpc_id=item["vpc_id"],
            region=item["region"],
            created_at=item["created_at"],
            description=item.get("description") or None,
            topology=VpcTopology(**item["topology"])
        )
