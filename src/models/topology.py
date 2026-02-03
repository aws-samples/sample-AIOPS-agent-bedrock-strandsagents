"""拓扑数据模型"""
from typing import Optional, Any
from pydantic import BaseModel


class TopologyNode(BaseModel):
    """拓扑节点 - 代表一个 AWS 资源"""
    id: str
    type: str  # vpc, subnet, igw, nat, ec2, etc.
    name: Optional[str] = None
    properties: dict[str, Any] = {}
    
    
class TopologyEdge(BaseModel):
    """拓扑边 - 代表资源间的关系"""
    source: str
    target: str
    relation: str  # contains, routes_to, attached_to, etc.
    

class VpcTopology(BaseModel):
    """VPC 完整拓扑"""
    vpc_id: str
    vpc_name: Optional[str] = None
    region: str
    nodes: list[TopologyNode] = []
    edges: list[TopologyEdge] = []
