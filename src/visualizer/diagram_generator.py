"""使用 diagrams 库生成 VPC 架构图"""
from diagrams import Diagram, Cluster, Edge
from diagrams.aws.network import VPC, PublicSubnet, PrivateSubnet, InternetGateway, NATGateway, RouteTable
from diagrams.aws.compute import EC2
from ..models import VpcTopology, TopologyNode


class DiagramGenerator:
    """将拓扑数据转换为架构图"""
    
    def __init__(self, topology: VpcTopology):
        self.topology = topology
        self.nodes_map: dict[str, TopologyNode] = {n.id: n for n in topology.nodes}
        
    def generate(self, output_path: str = "vpc_topology") -> str:
        """生成架构图，返回文件路径"""
        vpc_name = self.topology.vpc_name or self.topology.vpc_id
        
        with Diagram(
            f"VPC: {vpc_name}",
            filename=output_path,
            show=False,
            direction="TB"
        ):
            # Internet Gateway
            igw_nodes = self._get_nodes_by_type("igw")
            igw = None
            if igw_nodes:
                igw = InternetGateway("Internet Gateway")
            
            with Cluster(f"VPC: {vpc_name}\n{self._get_vpc_cidr()}"):
                # 按可用区分组 Subnets
                subnets = self._get_nodes_by_type("subnet")
                az_groups = self._group_subnets_by_az(subnets)
                
                subnet_diagram_nodes = {}
                nat_diagram_nodes = {}
                
                for az, az_subnets in az_groups.items():
                    with Cluster(f"AZ: {az}"):
                        for subnet in az_subnets:
                            is_public = subnet.properties.get("public", False)
                            subnet_label = f"{subnet.name or subnet.id}\n{subnet.properties.get('cidr', '')}"
                            
                            if is_public:
                                sn = PublicSubnet(subnet_label)
                            else:
                                sn = PrivateSubnet(subnet_label)
                            subnet_diagram_nodes[subnet.id] = sn
                            
                            # 该子网内的 EC2
                            ec2_in_subnet = self._get_ec2_in_subnet(subnet.id)
                            for ec2 in ec2_in_subnet:
                                ec2_label = ec2.name or ec2.id
                                ec2_node = EC2(ec2_label)
                                sn >> ec2_node
                            
                            # 该子网内的 NAT Gateway
                            nats_in_subnet = self._get_nat_in_subnet(subnet.id)
                            for nat in nats_in_subnet:
                                nat_label = nat.name or "NAT"
                                nat_node = NATGateway(nat_label)
                                nat_diagram_nodes[nat.id] = nat_node
                                sn >> nat_node
                
                # IGW 连接到公有子网
                if igw:
                    for subnet_id, sn_node in subnet_diagram_nodes.items():
                        subnet = self.nodes_map.get(subnet_id)
                        if subnet and subnet.properties.get("public"):
                            igw >> sn_node
        
        return f"{output_path}.png"

    def _get_vpc_cidr(self) -> str:
        """获取 VPC CIDR"""
        vpc_node = self.nodes_map.get(self.topology.vpc_id)
        if vpc_node:
            return vpc_node.properties.get("cidr", "")
        return ""
    
    def _get_nodes_by_type(self, node_type: str) -> list[TopologyNode]:
        """按类型获取节点"""
        return [n for n in self.topology.nodes if n.type == node_type]
    
    def _group_subnets_by_az(self, subnets: list[TopologyNode]) -> dict[str, list[TopologyNode]]:
        """按可用区分组子网"""
        groups = {}
        for subnet in subnets:
            az = subnet.properties.get("az", "unknown")
            if az not in groups:
                groups[az] = []
            groups[az].append(subnet)
        return groups
    
    def _get_ec2_in_subnet(self, subnet_id: str) -> list[TopologyNode]:
        """获取子网内的 EC2 实例"""
        result = []
        for edge in self.topology.edges:
            if edge.target == subnet_id and edge.relation == "in_subnet":
                node = self.nodes_map.get(edge.source)
                if node and node.type == "ec2":
                    result.append(node)
        return result
    
    def _get_nat_in_subnet(self, subnet_id: str) -> list[TopologyNode]:
        """获取子网内的 NAT Gateway"""
        result = []
        for edge in self.topology.edges:
            if edge.target == subnet_id and edge.relation == "in_subnet":
                node = self.nodes_map.get(edge.source)
                if node and node.type == "nat":
                    result.append(node)
        return result
