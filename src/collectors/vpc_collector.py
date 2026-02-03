"""VPC 拓扑收集器 - 收集 VPC 内所有网络资源"""
import boto3
from typing import Optional
from ..models.topology import TopologyNode, TopologyEdge, VpcTopology


class VpcCollector:
    """收集 VPC 相关的所有网络资源"""
    
    def __init__(self, region: str = "cn-north-1"):
        self.region = region
        self.ec2 = boto3.client("ec2", region_name=region)
        self.elb = boto3.client("elbv2", region_name=region)
        self.elb_classic = boto3.client("elb", region_name=region)
        # P0: 数据库
        self.rds = boto3.client("rds", region_name=region)
        self.elasticache = boto3.client("elasticache", region_name=region)
        # P1: 计算
        self.ecs = boto3.client("ecs", region_name=region)
        self.eks = boto3.client("eks", region_name=region)
        self.lambda_client = boto3.client("lambda", region_name=region)
        
    def _get_name_tag(self, tags: Optional[list]) -> Optional[str]:
        """从 Tags 中提取 Name"""
        if not tags:
            return None
        for tag in tags:
            if tag.get("Key") == "Name":
                return tag.get("Value")
        return None
    
    def list_vpcs(self) -> list[dict]:
        """列出所有 VPC"""
        response = self.ec2.describe_vpcs()
        vpcs = []
        for vpc in response.get("Vpcs", []):
            vpcs.append({
                "id": vpc["VpcId"],
                "cidr": vpc["CidrBlock"],
                "name": self._get_name_tag(vpc.get("Tags")),
                "is_default": vpc.get("IsDefault", False)
            })
        return vpcs
    
    def collect_topology(self, vpc_id: str) -> VpcTopology:
        """收集指定 VPC 的完整拓扑"""
        nodes = []
        edges = []
        
        # 1. VPC 本身
        vpc_info = self._collect_vpc(vpc_id)
        nodes.append(vpc_info["node"])
        vpc_name = vpc_info["name"]
        
        # 2. Subnets
        subnets = self._collect_subnets(vpc_id)
        for subnet in subnets:
            nodes.append(subnet)
            edges.append(TopologyEdge(
                source=vpc_id, target=subnet.id, relation="contains"
            ))

        # 3. Internet Gateway
        igws = self._collect_internet_gateways(vpc_id)
        for igw in igws:
            nodes.append(igw)
            edges.append(TopologyEdge(
                source=igw.id, target=vpc_id, relation="attached_to"
            ))
            
        # 4. NAT Gateways
        nats = self._collect_nat_gateways(vpc_id)
        for nat in nats:
            nodes.append(nat["node"])
            edges.append(TopologyEdge(
                source=nat["node"].id, target=nat["subnet_id"], relation="in_subnet"
            ))
            
        # 5. Route Tables
        route_tables = self._collect_route_tables(vpc_id)
        for rt in route_tables:
            nodes.append(rt["node"])
            # 关联到 subnet
            for assoc in rt["associations"]:
                if assoc.get("subnet_id"):
                    edges.append(TopologyEdge(
                        source=assoc["subnet_id"], target=rt["node"].id, relation="uses_route_table"
                    ))
                    
        # 6. EC2 Instances
        instances = self._collect_ec2_instances(vpc_id)
        for inst in instances:
            nodes.append(inst["node"])
            if inst.get("subnet_id"):
                edges.append(TopologyEdge(
                    source=inst["node"].id, target=inst["subnet_id"], relation="in_subnet"
                ))
                
        # 7. Security Groups
        sgs = self._collect_security_groups(vpc_id)
        for sg in sgs:
            nodes.append(sg)
            edges.append(TopologyEdge(
                source=sg.id, target=vpc_id, relation="belongs_to"
            ))
        
        # 8. VPC Endpoints
        endpoints = self._collect_vpc_endpoints(vpc_id)
        for ep in endpoints:
            nodes.append(ep["node"])
            edges.append(TopologyEdge(
                source=ep["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in ep.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=ep["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 9. VPC Peering Connections
        peerings = self._collect_vpc_peering(vpc_id)
        for peer in peerings:
            nodes.append(peer["node"])
            edges.append(TopologyEdge(
                source=peer["node"].id, target=vpc_id, relation="peered_with"
            ))
        
        # 10. Load Balancers (ALB/NLB)
        lbs = self._collect_load_balancers(vpc_id)
        for lb in lbs:
            nodes.append(lb["node"])
            edges.append(TopologyEdge(
                source=lb["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in lb.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=lb["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 11. Classic Load Balancers
        clbs = self._collect_classic_load_balancers(vpc_id)
        for clb in clbs:
            nodes.append(clb["node"])
            edges.append(TopologyEdge(
                source=clb["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in clb.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=clb["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 12. Transit Gateway Attachments
        tgw_attachments = self._collect_transit_gateway_attachments(vpc_id)
        for tgw in tgw_attachments:
            nodes.append(tgw["node"])
            edges.append(TopologyEdge(
                source=tgw["node"].id, target=vpc_id, relation="attached_to"
            ))
            for subnet_id in tgw.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=tgw["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 13. Network ACLs
        nacls = self._collect_network_acls(vpc_id)
        for nacl in nacls:
            nodes.append(nacl["node"])
            edges.append(TopologyEdge(
                source=nacl["node"].id, target=vpc_id, relation="belongs_to"
            ))
            for subnet_id in nacl.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=subnet_id, target=nacl["node"].id, relation="uses_nacl"
                ))
        
        # 14. RDS Instances (P0)
        rds_instances = self._collect_rds_instances(vpc_id)
        for rds in rds_instances:
            nodes.append(rds["node"])
            edges.append(TopologyEdge(
                source=rds["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in rds.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=rds["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 15. ElastiCache Clusters (P0)
        cache_clusters = self._collect_elasticache_clusters(vpc_id)
        for cache in cache_clusters:
            nodes.append(cache["node"])
            edges.append(TopologyEdge(
                source=cache["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in cache.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=cache["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 16. ECS Clusters & Services (P1)
        ecs_resources = self._collect_ecs_resources(vpc_id)
        for ecs in ecs_resources:
            nodes.append(ecs["node"])
            edges.append(TopologyEdge(
                source=ecs["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in ecs.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=ecs["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 17. EKS Clusters (P1)
        eks_clusters = self._collect_eks_clusters(vpc_id)
        for eks in eks_clusters:
            nodes.append(eks["node"])
            edges.append(TopologyEdge(
                source=eks["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in eks.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=eks["node"].id, target=subnet_id, relation="in_subnet"
                ))
        
        # 18. Lambda Functions in VPC (P1)
        lambda_functions = self._collect_lambda_functions(vpc_id)
        for func in lambda_functions:
            nodes.append(func["node"])
            edges.append(TopologyEdge(
                source=func["node"].id, target=vpc_id, relation="in_vpc"
            ))
            for subnet_id in func.get("subnet_ids", []):
                edges.append(TopologyEdge(
                    source=func["node"].id, target=subnet_id, relation="in_subnet"
                ))
            
        return VpcTopology(
            vpc_id=vpc_id,
            vpc_name=vpc_name,
            region=self.region,
            nodes=nodes,
            edges=edges
        )

    def _collect_vpc(self, vpc_id: str) -> dict:
        """收集 VPC 信息"""
        response = self.ec2.describe_vpcs(VpcIds=[vpc_id])
        vpc = response["Vpcs"][0]
        name = self._get_name_tag(vpc.get("Tags"))
        return {
            "node": TopologyNode(
                id=vpc_id,
                type="vpc",
                name=name,
                properties={
                    "cidr": vpc["CidrBlock"],
                    "state": vpc["State"]
                }
            ),
            "name": name
        }
    
    def _collect_subnets(self, vpc_id: str) -> list[TopologyNode]:
        """收集子网"""
        response = self.ec2.describe_subnets(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )
        nodes = []
        for subnet in response.get("Subnets", []):
            nodes.append(TopologyNode(
                id=subnet["SubnetId"],
                type="subnet",
                name=self._get_name_tag(subnet.get("Tags")),
                properties={
                    "cidr": subnet["CidrBlock"],
                    "az": subnet["AvailabilityZone"],
                    "public": subnet.get("MapPublicIpOnLaunch", False)
                }
            ))
        return nodes
    
    def _collect_internet_gateways(self, vpc_id: str) -> list[TopologyNode]:
        """收集 Internet Gateway"""
        response = self.ec2.describe_internet_gateways(
            Filters=[{"Name": "attachment.vpc-id", "Values": [vpc_id]}]
        )
        nodes = []
        for igw in response.get("InternetGateways", []):
            nodes.append(TopologyNode(
                id=igw["InternetGatewayId"],
                type="igw",
                name=self._get_name_tag(igw.get("Tags")),
                properties={}
            ))
        return nodes

    def _collect_nat_gateways(self, vpc_id: str) -> list[dict]:
        """收集 NAT Gateway"""
        response = self.ec2.describe_nat_gateways(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )
        results = []
        for nat in response.get("NatGateways", []):
            if nat["State"] != "deleted":
                results.append({
                    "node": TopologyNode(
                        id=nat["NatGatewayId"],
                        type="nat",
                        name=self._get_name_tag(nat.get("Tags")),
                        properties={
                            "state": nat["State"],
                            "type": nat.get("ConnectivityType", "public")
                        }
                    ),
                    "subnet_id": nat["SubnetId"]
                })
        return results
    
    def _collect_route_tables(self, vpc_id: str) -> list[dict]:
        """收集路由表"""
        response = self.ec2.describe_route_tables(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )
        results = []
        for rt in response.get("RouteTables", []):
            associations = []
            is_main = False
            for assoc in rt.get("Associations", []):
                if assoc.get("Main"):
                    is_main = True
                associations.append({
                    "subnet_id": assoc.get("SubnetId"),
                    "main": assoc.get("Main", False)
                })
            results.append({
                "node": TopologyNode(
                    id=rt["RouteTableId"],
                    type="route_table",
                    name=self._get_name_tag(rt.get("Tags")),
                    properties={
                        "is_main": is_main,
                        "route_count": len(rt.get("Routes", []))
                    }
                ),
                "associations": associations
            })
        return results

    def _collect_ec2_instances(self, vpc_id: str) -> list[dict]:
        """收集 EC2 实例"""
        response = self.ec2.describe_instances(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )
        results = []
        for reservation in response.get("Reservations", []):
            for inst in reservation.get("Instances", []):
                if inst["State"]["Name"] != "terminated":
                    results.append({
                        "node": TopologyNode(
                            id=inst["InstanceId"],
                            type="ec2",
                            name=self._get_name_tag(inst.get("Tags")),
                            properties={
                                "instance_type": inst["InstanceType"],
                                "state": inst["State"]["Name"],
                                "private_ip": inst.get("PrivateIpAddress"),
                                "public_ip": inst.get("PublicIpAddress")
                            }
                        ),
                        "subnet_id": inst.get("SubnetId")
                    })
        return results
    
    def _collect_security_groups(self, vpc_id: str) -> list[TopologyNode]:
        """收集安全组"""
        response = self.ec2.describe_security_groups(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )
        nodes = []
        for sg in response.get("SecurityGroups", []):
            nodes.append(TopologyNode(
                id=sg["GroupId"],
                type="security_group",
                name=sg.get("GroupName"),
                properties={
                    "description": sg.get("Description"),
                    "inbound_rules": len(sg.get("IpPermissions", [])),
                    "outbound_rules": len(sg.get("IpPermissionsEgress", []))
                }
            ))
        return nodes

    def _collect_vpc_endpoints(self, vpc_id: str) -> list[dict]:
        """收集 VPC Endpoints"""
        response = self.ec2.describe_vpc_endpoints(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )
        results = []
        for ep in response.get("VpcEndpoints", []):
            if ep["State"] != "deleted":
                results.append({
                    "node": TopologyNode(
                        id=ep["VpcEndpointId"],
                        type="vpc_endpoint",
                        name=self._get_name_tag(ep.get("Tags")),
                        properties={
                            "service": ep["ServiceName"],
                            "type": ep["VpcEndpointType"],
                            "state": ep["State"]
                        }
                    ),
                    "subnet_ids": ep.get("SubnetIds", [])
                })
        return results
    
    def _collect_vpc_peering(self, vpc_id: str) -> list[dict]:
        """收集 VPC Peering Connections"""
        results = []
        # 作为请求方
        response = self.ec2.describe_vpc_peering_connections(
            Filters=[{"Name": "requester-vpc-info.vpc-id", "Values": [vpc_id]}]
        )
        for peer in response.get("VpcPeeringConnections", []):
            if peer["Status"]["Code"] == "active":
                accepter = peer["AccepterVpcInfo"]
                results.append({
                    "node": TopologyNode(
                        id=peer["VpcPeeringConnectionId"],
                        type="vpc_peering",
                        name=self._get_name_tag(peer.get("Tags")),
                        properties={
                            "peer_vpc_id": accepter["VpcId"],
                            "peer_cidr": accepter.get("CidrBlock"),
                            "peer_region": accepter.get("Region"),
                            "status": peer["Status"]["Code"]
                        }
                    )
                })
        # 作为接受方
        response = self.ec2.describe_vpc_peering_connections(
            Filters=[{"Name": "accepter-vpc-info.vpc-id", "Values": [vpc_id]}]
        )
        for peer in response.get("VpcPeeringConnections", []):
            if peer["Status"]["Code"] == "active":
                requester = peer["RequesterVpcInfo"]
                results.append({
                    "node": TopologyNode(
                        id=peer["VpcPeeringConnectionId"],
                        type="vpc_peering",
                        name=self._get_name_tag(peer.get("Tags")),
                        properties={
                            "peer_vpc_id": requester["VpcId"],
                            "peer_cidr": requester.get("CidrBlock"),
                            "peer_region": requester.get("Region"),
                            "status": peer["Status"]["Code"]
                        }
                    )
                })
        return results

    def _collect_load_balancers(self, vpc_id: str) -> list[dict]:
        """收集 ALB/NLB"""
        results = []
        try:
            response = self.elb.describe_load_balancers()
            for lb in response.get("LoadBalancers", []):
                if lb.get("VpcId") == vpc_id:
                    subnet_ids = [az["SubnetId"] for az in lb.get("AvailabilityZones", []) if az.get("SubnetId")]
                    results.append({
                        "node": TopologyNode(
                            id=lb["LoadBalancerArn"].split("/")[-1],
                            type="alb" if lb["Type"] == "application" else "nlb",
                            name=lb["LoadBalancerName"],
                            properties={
                                "dns_name": lb["DNSName"],
                                "scheme": lb["Scheme"],
                                "type": lb["Type"],
                                "state": lb["State"]["Code"]
                            }
                        ),
                        "subnet_ids": subnet_ids
                    })
        except Exception:
            pass  # ELBv2 可能没有权限
        return results
    
    def _collect_classic_load_balancers(self, vpc_id: str) -> list[dict]:
        """收集 Classic Load Balancer"""
        results = []
        try:
            response = self.elb_classic.describe_load_balancers()
            for lb in response.get("LoadBalancerDescriptions", []):
                if lb.get("VPCId") == vpc_id:
                    results.append({
                        "node": TopologyNode(
                            id=lb["LoadBalancerName"],
                            type="clb",
                            name=lb["LoadBalancerName"],
                            properties={
                                "dns_name": lb["DNSName"],
                                "scheme": lb["Scheme"],
                                "listeners": len(lb.get("ListenerDescriptions", []))
                            }
                        ),
                        "subnet_ids": lb.get("Subnets", [])
                    })
        except Exception:
            pass  # ELB Classic 可能没有权限
        return results
    
    def _collect_transit_gateway_attachments(self, vpc_id: str) -> list[dict]:
        """收集 Transit Gateway Attachments"""
        results = []
        try:
            response = self.ec2.describe_transit_gateway_vpc_attachments(
                Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
            )
            for att in response.get("TransitGatewayVpcAttachments", []):
                if att["State"] != "deleted":
                    results.append({
                        "node": TopologyNode(
                            id=att["TransitGatewayAttachmentId"],
                            type="tgw_attachment",
                            name=self._get_name_tag(att.get("Tags")),
                            properties={
                                "tgw_id": att["TransitGatewayId"],
                                "state": att["State"]
                            }
                        ),
                        "subnet_ids": att.get("SubnetIds", [])
                    })
        except Exception:
            pass  # TGW 可能没有权限或不存在
        return results
    
    def _collect_network_acls(self, vpc_id: str) -> list[dict]:
        """收集 Network ACLs"""
        response = self.ec2.describe_network_acls(
            Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
        )
        results = []
        for nacl in response.get("NetworkAcls", []):
            subnet_ids = [assoc["SubnetId"] for assoc in nacl.get("Associations", []) if assoc.get("SubnetId")]
            results.append({
                "node": TopologyNode(
                    id=nacl["NetworkAclId"],
                    type="nacl",
                    name=self._get_name_tag(nacl.get("Tags")),
                    properties={
                        "is_default": nacl.get("IsDefault", False),
                        "inbound_rules": len([e for e in nacl.get("Entries", []) if not e["Egress"]]),
                        "outbound_rules": len([e for e in nacl.get("Entries", []) if e["Egress"]])
                    }
                ),
                "subnet_ids": subnet_ids
            })
        return results

    # ==================== P0: 数据库资源 ====================
    
    def _collect_rds_instances(self, vpc_id: str) -> list[dict]:
        """收集 RDS 实例（包括 Aurora）"""
        results = []
        try:
            # 先获取 VPC 内的子网组
            vpc_subnet_ids = set()
            subnets_response = self.ec2.describe_subnets(
                Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
            )
            for subnet in subnets_response.get("Subnets", []):
                vpc_subnet_ids.add(subnet["SubnetId"])
            
            # 获取所有 DB 实例
            response = self.rds.describe_db_instances()
            for db in response.get("DBInstances", []):
                # 检查是否在目标 VPC 中
                db_subnet_group = db.get("DBSubnetGroup", {})
                db_subnets = db_subnet_group.get("Subnets", [])
                db_subnet_ids = [s["SubnetIdentifier"] for s in db_subnets]
                
                # 如果有任何子网在目标 VPC 中
                if any(sid in vpc_subnet_ids for sid in db_subnet_ids):
                    engine = db.get("Engine", "")
                    db_type = "aurora" if "aurora" in engine else "rds"
                    
                    results.append({
                        "node": TopologyNode(
                            id=db["DBInstanceIdentifier"],
                            type=db_type,
                            name=db["DBInstanceIdentifier"],
                            properties={
                                "engine": engine,
                                "engine_version": db.get("EngineVersion"),
                                "instance_class": db.get("DBInstanceClass"),
                                "status": db.get("DBInstanceStatus"),
                                "endpoint": db.get("Endpoint", {}).get("Address"),
                                "port": db.get("Endpoint", {}).get("Port"),
                                "multi_az": db.get("MultiAZ", False),
                                "storage_type": db.get("StorageType"),
                                "allocated_storage": db.get("AllocatedStorage")
                            }
                        ),
                        "subnet_ids": [sid for sid in db_subnet_ids if sid in vpc_subnet_ids]
                    })
        except Exception as e:
            print(f"收集 RDS 实例失败: {e}")
        return results
    
    def _collect_elasticache_clusters(self, vpc_id: str) -> list[dict]:
        """收集 ElastiCache 集群（Redis/Memcached）"""
        results = []
        try:
            # 先获取 VPC 内的子网
            vpc_subnet_ids = set()
            subnets_response = self.ec2.describe_subnets(
                Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
            )
            for subnet in subnets_response.get("Subnets", []):
                vpc_subnet_ids.add(subnet["SubnetId"])
            
            # 获取子网组信息
            subnet_groups = {}
            try:
                sg_response = self.elasticache.describe_cache_subnet_groups()
                for sg in sg_response.get("CacheSubnetGroups", []):
                    subnet_ids = [s["SubnetIdentifier"] for s in sg.get("Subnets", [])]
                    if any(sid in vpc_subnet_ids for sid in subnet_ids):
                        subnet_groups[sg["CacheSubnetGroupName"]] = [
                            sid for sid in subnet_ids if sid in vpc_subnet_ids
                        ]
            except Exception:
                pass
            
            # 获取 ElastiCache 集群
            response = self.elasticache.describe_cache_clusters(ShowCacheNodeInfo=True)
            for cluster in response.get("CacheClusters", []):
                subnet_group_name = cluster.get("CacheSubnetGroupName")
                if subnet_group_name in subnet_groups:
                    engine = cluster.get("Engine", "")
                    cache_type = "redis" if engine == "redis" else "memcached"
                    
                    # 获取端点信息
                    endpoint = None
                    port = None
                    if cluster.get("ConfigurationEndpoint"):
                        endpoint = cluster["ConfigurationEndpoint"].get("Address")
                        port = cluster["ConfigurationEndpoint"].get("Port")
                    elif cluster.get("CacheNodes"):
                        node = cluster["CacheNodes"][0]
                        if node.get("Endpoint"):
                            endpoint = node["Endpoint"].get("Address")
                            port = node["Endpoint"].get("Port")
                    
                    results.append({
                        "node": TopologyNode(
                            id=cluster["CacheClusterId"],
                            type=cache_type,
                            name=cluster["CacheClusterId"],
                            properties={
                                "engine": engine,
                                "engine_version": cluster.get("EngineVersion"),
                                "node_type": cluster.get("CacheNodeType"),
                                "status": cluster.get("CacheClusterStatus"),
                                "num_nodes": cluster.get("NumCacheNodes"),
                                "endpoint": endpoint,
                                "port": port
                            }
                        ),
                        "subnet_ids": subnet_groups.get(subnet_group_name, [])
                    })
        except Exception as e:
            print(f"收集 ElastiCache 集群失败: {e}")
        return results
    
    # ==================== P1: 计算资源 ====================
    
    def _collect_ecs_resources(self, vpc_id: str) -> list[dict]:
        """收集 ECS 集群和服务"""
        results = []
        try:
            # 获取 VPC 内的子网
            vpc_subnet_ids = set()
            subnets_response = self.ec2.describe_subnets(
                Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
            )
            for subnet in subnets_response.get("Subnets", []):
                vpc_subnet_ids.add(subnet["SubnetId"])
            
            # 列出所有 ECS 集群
            clusters_response = self.ecs.list_clusters()
            cluster_arns = clusters_response.get("clusterArns", [])
            
            if not cluster_arns:
                return results
            
            # 获取集群详情
            clusters_detail = self.ecs.describe_clusters(clusters=cluster_arns)
            
            for cluster in clusters_detail.get("clusters", []):
                cluster_arn = cluster["clusterArn"]
                cluster_name = cluster["clusterName"]
                
                # 列出集群中的服务
                services_response = self.ecs.list_services(cluster=cluster_arn)
                service_arns = services_response.get("serviceArns", [])
                
                if not service_arns:
                    continue
                
                # 获取服务详情
                services_detail = self.ecs.describe_services(
                    cluster=cluster_arn,
                    services=service_arns
                )
                
                for service in services_detail.get("services", []):
                    # 检查服务是否在目标 VPC 中
                    network_config = service.get("networkConfiguration", {})
                    awsvpc_config = network_config.get("awsvpcConfiguration", {})
                    service_subnets = awsvpc_config.get("subnets", [])
                    
                    if any(sid in vpc_subnet_ids for sid in service_subnets):
                        results.append({
                            "node": TopologyNode(
                                id=f"ecs-{service['serviceName']}",
                                type="ecs",
                                name=service["serviceName"],
                                properties={
                                    "cluster": cluster_name,
                                    "status": service.get("status"),
                                    "desired_count": service.get("desiredCount"),
                                    "running_count": service.get("runningCount"),
                                    "launch_type": service.get("launchType"),
                                    "task_definition": service.get("taskDefinition", "").split("/")[-1]
                                }
                            ),
                            "subnet_ids": [sid for sid in service_subnets if sid in vpc_subnet_ids]
                        })
        except Exception as e:
            print(f"收集 ECS 资源失败: {e}")
        return results
    
    def _collect_eks_clusters(self, vpc_id: str) -> list[dict]:
        """收集 EKS 集群"""
        results = []
        try:
            # 列出所有 EKS 集群
            clusters_response = self.eks.list_clusters()
            cluster_names = clusters_response.get("clusters", [])
            
            for cluster_name in cluster_names:
                # 获取集群详情
                cluster_detail = self.eks.describe_cluster(name=cluster_name)
                cluster = cluster_detail.get("cluster", {})
                
                # 检查是否在目标 VPC 中
                resources_vpc_config = cluster.get("resourcesVpcConfig", {})
                cluster_vpc_id = resources_vpc_config.get("vpcId")
                
                if cluster_vpc_id == vpc_id:
                    subnet_ids = resources_vpc_config.get("subnetIds", [])
                    
                    results.append({
                        "node": TopologyNode(
                            id=f"eks-{cluster_name}",
                            type="eks",
                            name=cluster_name,
                            properties={
                                "status": cluster.get("status"),
                                "version": cluster.get("version"),
                                "endpoint": cluster.get("endpoint"),
                                "platform_version": cluster.get("platformVersion"),
                                "endpoint_public": resources_vpc_config.get("endpointPublicAccess"),
                                "endpoint_private": resources_vpc_config.get("endpointPrivateAccess")
                            }
                        ),
                        "subnet_ids": subnet_ids
                    })
        except Exception as e:
            print(f"收集 EKS 集群失败: {e}")
        return results
    
    def _collect_lambda_functions(self, vpc_id: str) -> list[dict]:
        """收集 VPC 内的 Lambda 函数"""
        results = []
        try:
            # 获取 VPC 内的子网
            vpc_subnet_ids = set()
            subnets_response = self.ec2.describe_subnets(
                Filters=[{"Name": "vpc-id", "Values": [vpc_id]}]
            )
            for subnet in subnets_response.get("Subnets", []):
                vpc_subnet_ids.add(subnet["SubnetId"])
            
            # 列出所有 Lambda 函数
            paginator = self.lambda_client.get_paginator("list_functions")
            
            for page in paginator.paginate():
                for func in page.get("Functions", []):
                    # 检查是否配置了 VPC
                    vpc_config = func.get("VpcConfig", {})
                    func_vpc_id = vpc_config.get("VpcId")
                    
                    if func_vpc_id == vpc_id:
                        subnet_ids = vpc_config.get("SubnetIds", [])
                        
                        results.append({
                            "node": TopologyNode(
                                id=f"lambda-{func['FunctionName']}",
                                type="lambda",
                                name=func["FunctionName"],
                                properties={
                                    "runtime": func.get("Runtime"),
                                    "memory": func.get("MemorySize"),
                                    "timeout": func.get("Timeout"),
                                    "handler": func.get("Handler"),
                                    "code_size": func.get("CodeSize"),
                                    "last_modified": func.get("LastModified")
                                }
                            ),
                            "subnet_ids": [sid for sid in subnet_ids if sid in vpc_subnet_ids]
                        })
        except Exception as e:
            print(f"收集 Lambda 函数失败: {e}")
        return results
