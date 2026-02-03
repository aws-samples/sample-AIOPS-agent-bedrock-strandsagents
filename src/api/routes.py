"""API 路由"""
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from ..collectors import VpcCollector
from ..models import VpcTopology
from ..visualizer import DiagramGenerator
import os
import tempfile

router = APIRouter(prefix="/api/v1", tags=["topology"])


@router.get("/regions")
def list_regions():
    """列出支持的区域"""
    return {
        "regions": [
            # AWS 中国区
            {"id": "cn-north-1", "name_zh": "北京", "name_en": "Beijing"},
            {"id": "cn-northwest-1", "name_zh": "宁夏", "name_en": "Ningxia"},
            # AWS Global (常用区域)
            {"id": "us-east-1", "name_zh": "美东 (弗吉尼亚)", "name_en": "US East (N. Virginia)"},
            {"id": "us-west-2", "name_zh": "美西 (俄勒冈)", "name_en": "US West (Oregon)"},
            {"id": "ap-northeast-1", "name_zh": "东京", "name_en": "Tokyo"},
            {"id": "ap-southeast-1", "name_zh": "新加坡", "name_en": "Singapore"},
            {"id": "eu-west-1", "name_zh": "爱尔兰", "name_en": "Ireland"},
        ]
    }


@router.get("/vpcs")
def list_vpcs(region: str = Query(default="us-east-1", description="AWS 区域")):
    """列出指定区域的所有 VPC"""
    try:
        collector = VpcCollector(region=region)
        vpcs = collector.list_vpcs()
        return {"vpcs": vpcs, "region": region}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/topology/{vpc_id}", response_model=VpcTopology)
def get_vpc_topology(
    vpc_id: str,
    region: str = Query(default="us-east-1", description="AWS 区域")
):
    """获取指定 VPC 的完整拓扑"""
    try:
        collector = VpcCollector(region=region)
        topology = collector.collect_topology(vpc_id)
        return topology
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/topology/{vpc_id}/diagram")
def get_vpc_diagram(
    vpc_id: str,
    region: str = Query(default="us-east-1", description="AWS 区域")
):
    """生成并返回 VPC 架构图"""
    try:
        collector = VpcCollector(region=region)
        topology = collector.collect_topology(vpc_id)
        
        # 生成图表到临时目录
        temp_dir = tempfile.mkdtemp()
        output_path = os.path.join(temp_dir, "vpc_topology")
        
        generator = DiagramGenerator(topology)
        image_path = generator.generate(output_path)
        
        return FileResponse(
            image_path,
            media_type="image/png",
            filename=f"{vpc_id}_topology.png"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
