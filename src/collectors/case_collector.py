"""AWS Support 案例收集器"""
import boto3
from typing import List, Dict, Optional
from datetime import datetime, timedelta


class CaseCollector:
    """收集 AWS Support 案例"""
    
    def __init__(self, region: str = "us-east-1"):
        """
        初始化案例收集器
        Args:
            region: AWS 区域，中国区域使用 cn-north-1 或 cn-northwest-1，
                   全球区域使用 us-east-1（Support API 全球端点）
        """
        self.region = region
        # 中国区域使用中国区 Support 端点，全球区域使用 us-east-1
        if region.startswith("cn-"):
            self.support = boto3.client("support", region_name=region)
        else:
            # 全球 Support API 只在 us-east-1 可用
            self.support = boto3.client("support", region_name="us-east-1")
    
    def get_all_cases(self, include_resolved: bool = False) -> List[Dict]:
        """获取所有案例（技术支持 + 账单支持）"""
        cases = []
        
        # 先列出所有可用的服务
        try:
            services_response = self.support.describe_services(language="zh")
            available_services = [s.get("code") for s in services_response.get("services", [])]
            print(f"可用的 Support 服务: {available_services}")
        except Exception as e:
            print(f"获取服务列表失败: {e}")
            available_services = []
        
        # 不指定服务代码，获取所有案例
        try:
            response = self.support.describe_cases(
                includeResolvedCases=include_resolved,
                includeCommunications=True,
                language="zh"
            )
            for case in response.get("cases", []):
                cases.append(self._format_case(case))
            
            # 处理分页
            next_token = response.get("nextToken")
            while next_token:
                response = self.support.describe_cases(
                    includeResolvedCases=include_resolved,
                    includeCommunications=True,
                    language="zh",
                    nextToken=next_token
                )
                for case in response.get("cases", []):
                    cases.append(self._format_case(case))
                next_token = response.get("nextToken")
                
            print(f"获取到 {len(cases)} 个案例")
        except Exception as e:
            error_msg = str(e)
            print(f"获取案例失败: {error_msg}")
            
            # 如果默认方式失败，尝试按服务代码逐个获取
            if available_services:
                for service_code in available_services:
                    try:
                        response = self.support.describe_cases(
                            includeResolvedCases=include_resolved,
                            includeCommunications=True,
                            language="zh",
                            serviceCodeList=[service_code]
                        )
                        for case in response.get("cases", []):
                            case_id = case.get("caseId")
                            if not any(c["case_id"] == case_id for c in cases):
                                cases.append(self._format_case(case))
                        print(f"服务 {service_code}: 获取到案例")
                    except Exception as se:
                        print(f"服务 {service_code} 获取失败: {se}")
        
        return cases
    
    def get_case_by_id(self, case_id: str) -> Optional[Dict]:
        """获取单个案例详情"""
        try:
            response = self.support.describe_cases(
                caseIdList=[case_id],
                includeCommunications=True,
                language="zh"
            )
            cases = response.get("cases", [])
            if cases:
                return self._format_case(cases[0])
        except Exception as e:
            print(f"获取案例 {case_id} 失败: {e}")
        return None
    
    def get_cases_pending_response(self) -> List[Dict]:
        """获取等待客户回复的案例"""
        all_cases = self.get_all_cases()
        return [c for c in all_cases if c.get("status") == "pending-customer-action"]
    
    def get_cases_awaiting_reply(self, hours: int = 24) -> List[Dict]:
        """获取超过指定小时未回复的案例"""
        all_cases = self.get_all_cases()
        threshold = datetime.utcnow() - timedelta(hours=hours)
        
        result = []
        for case in all_cases:
            if case.get("status") in ["opened", "pending-customer-action"]:
                last_comm = case.get("last_communication_time")
                if last_comm:
                    try:
                        last_time = datetime.fromisoformat(last_comm.replace("Z", "+00:00"))
                        if last_time.replace(tzinfo=None) < threshold:
                            case["hours_since_reply"] = int((datetime.utcnow() - last_time.replace(tzinfo=None)).total_seconds() / 3600)
                            result.append(case)
                    except:
                        pass
        return result
    
    def _format_case(self, case: Dict) -> Dict:
        """格式化案例数据"""
        communications = case.get("recentCommunications", {}).get("communications", [])
        
        # 计算最后回复时间和回复者
        last_comm_time = None
        last_comm_by = None
        aws_replies = []
        customer_replies = []
        
        for comm in communications:
            submitted_by = comm.get("submittedBy", "")
            time_created = comm.get("timeCreated", "")
            
            if "Amazon Web Services" in submitted_by:
                aws_replies.append(comm)
            else:
                customer_replies.append(comm)
            
            if not last_comm_time or time_created > last_comm_time:
                last_comm_time = time_created
                last_comm_by = "aws" if "Amazon Web Services" in submitted_by else "customer"
        
        return {
            "case_id": case.get("caseId"),
            "display_id": case.get("displayId"),
            "subject": case.get("subject"),
            "status": case.get("status"),
            "severity_code": case.get("severityCode"),
            "category_code": case.get("categoryCode"),
            "service_code": case.get("serviceCode"),
            "submitted_by": case.get("submittedBy"),
            "time_created": case.get("timeCreated"),
            "last_communication_time": last_comm_time,
            "last_communication_by": last_comm_by,
            "communications": communications,
            "aws_reply_count": len(aws_replies),
            "customer_reply_count": len(customer_replies),
            "cc_email_addresses": case.get("ccEmailAddresses", []),
            "language": case.get("language")
        }
    
    def add_communication(self, case_id: str, body: str, 
                          cc_addresses: List[str] = None) -> Dict:
        """添加案例回复"""
        try:
            params = {
                "caseId": case_id,
                "communicationBody": body
            }
            if cc_addresses:
                params["ccEmailAddresses"] = cc_addresses
            
            response = self.support.add_communication_to_case(**params)
            return {"success": True, "result": response.get("result")}
        except Exception as e:
            return {"success": False, "error": str(e)}
