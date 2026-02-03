"""导出服务 - 支持 PNG 下载和 S3 上传"""
import boto3
import os
import tempfile
from datetime import datetime
from typing import Optional
from ..models.topology import VpcTopology
from ..visualizer import DiagramGenerator


class ExportService:
    """拓扑导出服务"""
    
    def __init__(self, region: str = "cn-north-1"):
        self.region = region
        # 根据区域选择正确的 S3 endpoint
        if region.startswith("cn-"):
            # 中国区域
            self.s3 = boto3.client("s3", region_name=region)
        else:
            # 全球区域
            self.s3 = boto3.client("s3", region_name=region)
    
    def generate_diagram(self, topology: VpcTopology, output_dir: str = None) -> str:
        """生成架构图，返回文件路径"""
        if output_dir is None:
            output_dir = tempfile.mkdtemp()
        
        filename = f"vpc-{topology.vpc_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        output_path = os.path.join(output_dir, filename)
        
        generator = DiagramGenerator(topology)
        return generator.generate(output_path)
    
    def export_to_s3(self, topology: VpcTopology, bucket: str, 
                     prefix: str = "vpc-topology", 
                     workspace_id: str = None,
                     snapshot_id: str = None) -> dict:
        """导出架构图到 S3"""
        # 生成图片
        image_path = self.generate_diagram(topology)
        
        # 构建 S3 key
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        if workspace_id and snapshot_id:
            s3_key = f"{prefix}/workspaces/{workspace_id}/snapshots/{snapshot_id}.png"
        else:
            s3_key = f"{prefix}/live/{topology.vpc_id}/{timestamp}.png"
        
        # 上传到 S3
        with open(image_path, "rb") as f:
            self.s3.put_object(
                Bucket=bucket,
                Key=s3_key,
                Body=f,
                ContentType="image/png",
                Metadata={
                    "vpc_id": topology.vpc_id,
                    "vpc_name": topology.vpc_name or "",
                    "region": topology.region,
                    "node_count": str(len(topology.nodes)),
                    "exported_at": datetime.now().isoformat()
                }
            )
        
        # 清理临时文件
        os.remove(image_path)
        
        return {
            "bucket": bucket,
            "key": s3_key
        }
    
    def list_buckets(self) -> list[dict]:
        """列出可用的 S3 存储桶（根据区域过滤）"""
        try:
            response = self.s3.list_buckets()
            buckets = []
            for bucket in response.get("Buckets", []):
                bucket_name = bucket["Name"]
                # 尝试获取 bucket 的区域，过滤出当前区域的 bucket
                try:
                    location = self.s3.get_bucket_location(Bucket=bucket_name)
                    bucket_region = location.get("LocationConstraint") or "us-east-1"
                    
                    # 中国区域只显示中国区域的 bucket，全球区域只显示全球区域的 bucket
                    is_china_region = self.region.startswith("cn-")
                    is_china_bucket = bucket_region.startswith("cn-")
                    
                    if is_china_region == is_china_bucket:
                        buckets.append({
                            "name": bucket_name,
                            "region": bucket_region,
                            "created_at": bucket["CreationDate"].isoformat()
                        })
                except Exception:
                    # 如果无法获取区域，跳过该 bucket
                    pass
            return sorted(buckets, key=lambda x: x["name"])
        except Exception as e:
            print(f"列出 S3 存储桶失败: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def list_exports(self, bucket: str, prefix: str = "vpc-topology", 
                     vpc_id: str = None, workspace_id: str = None) -> list[dict]:
        """列出已导出的文件"""
        if workspace_id:
            search_prefix = f"{prefix}/workspaces/{workspace_id}/"
        elif vpc_id:
            search_prefix = f"{prefix}/live/{vpc_id}/"
        else:
            search_prefix = f"{prefix}/"
        
        response = self.s3.list_objects_v2(Bucket=bucket, Prefix=search_prefix)
        
        exports = []
        for obj in response.get("Contents", []):
            if obj["Key"].endswith(".png"):
                exports.append({
                    "key": obj["Key"],
                    "size": obj["Size"],
                    "last_modified": obj["LastModified"].isoformat()
                })
        
        return sorted(exports, key=lambda x: x["last_modified"], reverse=True)
