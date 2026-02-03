"""AWS 账单数据收集器"""
import boto3
from typing import List, Dict
from datetime import datetime, timedelta


class BillingCollector:
    """收集 AWS 账单和成本数据"""
    
    def __init__(self, region: str = "us-east-1"):
        # Cost Explorer API - Global 区域使用 us-east-1
        self.ce = boto3.client("ce", region_name="us-east-1")
        self.region = region
    
    def get_monthly_cost(self, months: int = 6) -> List[Dict]:
        """获取最近几个月的月度成本"""
        # end_date 需要是下个月1号才能包含当月数据
        today = datetime.now()
        if today.month == 12:
            end_date = today.replace(year=today.year + 1, month=1, day=1)
        else:
            end_date = today.replace(month=today.month + 1, day=1)
        start_date = (today - timedelta(days=months * 30)).replace(day=1)
        
        try:
            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    "Start": start_date.strftime("%Y-%m-%d"),
                    "End": end_date.strftime("%Y-%m-%d")
                },
                Granularity="MONTHLY",
                Metrics=["UnblendedCost", "UsageQuantity"],
                GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}]
            )
            
            results = []
            for period in response.get("ResultsByTime", []):
                period_data = {
                    "start": period["TimePeriod"]["Start"],
                    "end": period["TimePeriod"]["End"],
                    "services": []
                }
                
                total_cost = 0
                for group in period.get("Groups", []):
                    service_name = group["Keys"][0]
                    cost = float(group["Metrics"]["UnblendedCost"]["Amount"])
                    unit = group["Metrics"]["UnblendedCost"]["Unit"]
                    
                    if cost > 0:
                        period_data["services"].append({
                            "service": service_name,
                            "cost": round(cost, 2),
                            "unit": unit
                        })
                        total_cost += cost
                
                period_data["total_cost"] = round(total_cost, 2)
                period_data["services"].sort(key=lambda x: x["cost"], reverse=True)
                results.append(period_data)
            
            return results
        except Exception as e:
            print(f"获取月度成本失败: {e}")
            return []
    
    def get_daily_cost(self, days: int = 30) -> List[Dict]:
        """获取最近几天的日成本"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        try:
            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    "Start": start_date.strftime("%Y-%m-%d"),
                    "End": end_date.strftime("%Y-%m-%d")
                },
                Granularity="DAILY",
                Metrics=["UnblendedCost"]
            )
            
            results = []
            for period in response.get("ResultsByTime", []):
                cost = float(period["Total"]["UnblendedCost"]["Amount"])
                results.append({
                    "date": period["TimePeriod"]["Start"],
                    "cost": round(cost, 2),
                    "unit": period["Total"]["UnblendedCost"]["Unit"]
                })
            
            return results
        except Exception as e:
            print(f"获取日成本失败: {e}")
            return []
    
    def get_service_breakdown(self, days: int = 30) -> List[Dict]:
        """获取按服务分类的成本明细"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        try:
            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    "Start": start_date.strftime("%Y-%m-%d"),
                    "End": end_date.strftime("%Y-%m-%d")
                },
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}]
            )
            
            service_costs = {}
            for period in response.get("ResultsByTime", []):
                for group in period.get("Groups", []):
                    service = group["Keys"][0]
                    cost = float(group["Metrics"]["UnblendedCost"]["Amount"])
                    service_costs[service] = service_costs.get(service, 0) + cost
            
            results = [
                {"service": k, "cost": round(v, 2)}
                for k, v in service_costs.items() if v > 0
            ]
            results.sort(key=lambda x: x["cost"], reverse=True)
            
            return results
        except Exception as e:
            print(f"获取服务明细失败: {e}")
            return []
    
    def get_cost_forecast(self, days: int = 30) -> Dict:
        """获取成本预测"""
        start_date = datetime.now()
        end_date = start_date + timedelta(days=days)
        
        try:
            response = self.ce.get_cost_forecast(
                TimePeriod={
                    "Start": start_date.strftime("%Y-%m-%d"),
                    "End": end_date.strftime("%Y-%m-%d")
                },
                Metric="UNBLENDED_COST",
                Granularity="MONTHLY"
            )
            
            return {
                "total_forecast": round(float(response.get("Total", {}).get("Amount", 0)), 2),
                "unit": response.get("Total", {}).get("Unit", "CNY"),
                "forecast_by_period": [
                    {
                        "start": p["TimePeriod"]["Start"],
                        "end": p["TimePeriod"]["End"],
                        "mean": round(float(p["MeanValue"]), 2)
                    }
                    for p in response.get("ForecastResultsByTime", [])
                ]
            }
        except Exception as e:
            print(f"获取成本预测失败: {e}")
            return {"total_forecast": 0, "unit": "CNY", "forecast_by_period": []}
    
    def get_top_cost_resources(self, days: int = 30, limit: int = 20) -> List[Dict]:
        """获取成本最高的资源"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        try:
            response = self.ce.get_cost_and_usage(
                TimePeriod={
                    "Start": start_date.strftime("%Y-%m-%d"),
                    "End": end_date.strftime("%Y-%m-%d")
                },
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
                GroupBy=[
                    {"Type": "DIMENSION", "Key": "SERVICE"},
                    {"Type": "DIMENSION", "Key": "USAGE_TYPE"}
                ]
            )
            
            resource_costs = {}
            for period in response.get("ResultsByTime", []):
                for group in period.get("Groups", []):
                    key = f"{group['Keys'][0]} - {group['Keys'][1]}"
                    cost = float(group["Metrics"]["UnblendedCost"]["Amount"])
                    resource_costs[key] = resource_costs.get(key, 0) + cost
            
            results = [
                {"resource": k, "cost": round(v, 2)}
                for k, v in resource_costs.items() if v > 0
            ]
            results.sort(key=lambda x: x["cost"], reverse=True)
            
            return results[:limit]
        except Exception as e:
            print(f"获取资源成本失败: {e}")
            return []
    
    def get_billing_summary(self) -> Dict:
        """获取账单摘要"""
        monthly = self.get_monthly_cost(3)
        daily = self.get_daily_cost(7)
        services = self.get_service_breakdown(30)
        forecast = self.get_cost_forecast(30)
        
        # monthly 按时间升序排列，最后一个是当月，倒数第二个是上月
        current_month = monthly[-1]["total_cost"] if monthly else 0
        last_month = monthly[-2]["total_cost"] if len(monthly) > 1 else 0
        
        if last_month > 0:
            trend_percent = round((current_month - last_month) / last_month * 100, 1)
        else:
            trend_percent = 0
        
        return {
            "current_month_cost": current_month,
            "last_month_cost": last_month,
            "trend_percent": trend_percent,
            "forecast_cost": forecast.get("total_forecast", 0),
            "top_services": services[:5],
            "daily_costs": daily,
            "monthly_costs": monthly
        }
