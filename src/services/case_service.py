"""案例管理服务"""
import os
import json
import threading
import time
import boto3
from typing import Dict, List, Optional
from datetime import datetime
from ..collectors.case_collector import CaseCollector


# 案例配置文件
CASE_CONFIG_FILE = os.path.join(os.path.dirname(__file__), "../../data/case_config.json")


class CaseConfig:
    """案例配置"""
    def __init__(self):
        self.auto_remind_cases: Dict[str, dict] = {}  # case_id -> {enabled, interval_hours}
        self.watch_mode_cases: Dict[str, dict] = {}   # case_id -> {enabled, sns_topic_arn}
        self.quality_scores: Dict[str, dict] = {}     # case_id -> {score, reason, timestamp}
    
    def to_dict(self) -> dict:
        return {
            "auto_remind_cases": self.auto_remind_cases,
            "watch_mode_cases": self.watch_mode_cases,
            "quality_scores": self.quality_scores
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "CaseConfig":
        config = cls()
        config.auto_remind_cases = data.get("auto_remind_cases", {})
        config.watch_mode_cases = data.get("watch_mode_cases", {})
        config.quality_scores = data.get("quality_scores", {})
        return config


class CaseService:
    """案例管理服务"""
    
    def __init__(self, region: str = "us-east-1"):
        self.region = region
        self.collector = CaseCollector(region=region)
        self.config = self._load_config()
        self._watch_thread: Optional[threading.Thread] = None
        self._watch_running = False
        self._watch_stop_event = threading.Event()
        self._last_check: Dict[str, str] = {}  # case_id -> last_comm_time
    
    def set_region(self, region: str):
        """切换区域"""
        if region != self.region:
            self.region = region
            self.collector = CaseCollector(region=region)
    
    def _load_config(self) -> CaseConfig:
        """加载配置"""
        if os.path.exists(CASE_CONFIG_FILE):
            try:
                with open(CASE_CONFIG_FILE, "r", encoding="utf-8") as f:
                    return CaseConfig.from_dict(json.load(f))
            except:
                pass
        return CaseConfig()
    
    def _save_config(self):
        """保存配置"""
        os.makedirs(os.path.dirname(CASE_CONFIG_FILE), exist_ok=True)
        with open(CASE_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config.to_dict(), f, ensure_ascii=False, indent=2)
    
    def get_all_cases(self, include_resolved: bool = False) -> List[Dict]:
        """获取所有案例，附加配置信息"""
        cases = self.collector.get_all_cases(include_resolved)
        
        for case in cases:
            case_id = case["case_id"]
            # 附加自动催促配置
            remind_cfg = self.config.auto_remind_cases.get(case_id, {})
            case["auto_remind_enabled"] = remind_cfg.get("enabled", False)
            case["remind_interval_hours"] = remind_cfg.get("interval_hours", 24)
            
            # 附加看守模式配置
            watch_cfg = self.config.watch_mode_cases.get(case_id, {})
            case["watch_mode_enabled"] = watch_cfg.get("enabled", False)
            case["watch_sns_topic"] = watch_cfg.get("sns_topic_arn", "")
            
            # 附加质量评分
            quality = self.config.quality_scores.get(case_id, {})
            case["quality_score"] = quality.get("score")
            case["quality_reason"] = quality.get("reason")
            case["quality_timestamp"] = quality.get("timestamp")
            
            # 计算是否需要催促
            case["needs_reminder"] = self._check_needs_reminder(case)
        
        return cases
    
    def _check_needs_reminder(self, case: Dict) -> bool:
        """检查案例是否需要催促"""
        if case.get("status") not in ["opened", "pending-customer-action"]:
            return False
        
        # 如果最后回复是 AWS，且超过24小时
        if case.get("last_communication_by") == "aws":
            last_time = case.get("last_communication_time")
            if last_time:
                try:
                    from datetime import timezone
                    last_dt = datetime.fromisoformat(last_time.replace("Z", "+00:00"))
                    hours_passed = (datetime.now(timezone.utc) - last_dt).total_seconds() / 3600
                    return hours_passed > 24
                except:
                    pass
        return False
    
    def set_auto_remind(self, case_id: str, enabled: bool, interval_hours: int = 24) -> Dict:
        """设置自动催促"""
        self.config.auto_remind_cases[case_id] = {
            "enabled": enabled,
            "interval_hours": interval_hours
        }
        self._save_config()
        return {"success": True, "case_id": case_id, "enabled": enabled}
    
    def set_watch_mode(self, case_id: str, enabled: bool, sns_topic_arn: str = "") -> Dict:
        """设置看守模式"""
        self.config.watch_mode_cases[case_id] = {
            "enabled": enabled,
            "sns_topic_arn": sns_topic_arn
        }
        self._save_config()
        
        # 如果启用看守模式，启动监控线程
        if enabled and not self._watch_running:
            self._start_watch_thread()
        
        return {"success": True, "case_id": case_id, "enabled": enabled}
    
    def save_quality_score(self, case_id: str, score: int, reason: str) -> Dict:
        """保存质量评分"""
        self.config.quality_scores[case_id] = {
            "score": score,
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat()
        }
        self._save_config()
        return {"success": True}
    
    def _start_watch_thread(self):
        """启动看守线程"""
        if self._watch_running:
            return
        
        self._watch_running = True
        self._watch_thread = threading.Thread(target=self._watch_loop, daemon=True)
        self._watch_thread.start()
    
    def _watch_loop(self):
        """看守循环 - 定期检查案例回复"""
        while self._watch_running:
            try:
                self._check_watched_cases()
            except Exception as e:
                print(f"看守检查失败: {e}")
            
            # 每5分钟检查一次，使用 Event.wait 支持快速退出
            if self._watch_stop_event.wait(timeout=300):
                break
    
    def _check_watched_cases(self):
        """检查看守的案例"""
        # 检查是否在看守时间段（18:00 - 09:00）
        now = datetime.now()
        hour = now.hour
        if not (hour >= 18 or hour < 9):
            return
        
        for case_id, cfg in self.config.watch_mode_cases.items():
            if not cfg.get("enabled"):
                continue
            
            sns_topic = cfg.get("sns_topic_arn")
            if not sns_topic:
                continue
            
            # 获取案例最新状态
            case = self.collector.get_case_by_id(case_id)
            if not case:
                continue
            
            # 检查是否有新的 AWS 回复
            last_comm_time = case.get("last_communication_time")
            last_known = self._last_check.get(case_id)
            
            if last_comm_time and last_comm_time != last_known:
                if case.get("last_communication_by") == "aws":
                    # 有新的 AWS 回复，发送通知
                    self._send_watch_notification(case, sns_topic)
                
                self._last_check[case_id] = last_comm_time
    
    def _send_watch_notification(self, case: Dict, sns_topic_arn: str):
        """发送看守通知"""
        try:
            # 从 ARN 中提取区域
            # ARN 格式: arn:aws:sns:region:account-id:topic-name
            arn_parts = sns_topic_arn.split(":")
            region = arn_parts[3] if len(arn_parts) > 3 else "us-east-1"
            
            sns = boto3.client("sns", region_name=region)
            
            # 获取最新回复内容
            communications = case.get("communications", [])
            latest_reply = ""
            if communications:
                for comm in communications:
                    if "Amazon Web Services" in comm.get("submittedBy", ""):
                        latest_reply = comm.get("body", "")[:500]
                        break
            
            subject = f"[案例看守] {case.get('display_id')} 有新回复"
            message = f"""AWS Support 案例有新回复

案例编号: {case.get('display_id')}
案例主题: {case.get('subject')}
状态: {case.get('status')}
严重级别: {case.get('severity_code')}

最新回复摘要:
{latest_reply}

---
此消息由 VPC Topology 案例看守系统自动发送
时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
            
            sns.publish(
                TopicArn=sns_topic_arn,
                Subject=subject[:100],
                Message=message
            )
            print(f"已发送看守通知: {case.get('display_id')}")
        except Exception as e:
            print(f"发送看守通知失败: {e}")
    
    def get_watch_status(self) -> Dict:
        """获取看守状态"""
        active_watches = sum(1 for cfg in self.config.watch_mode_cases.values() if cfg.get("enabled"))
        return {
            "running": self._watch_running,
            "active_watches": active_watches,
            "total_configured": len(self.config.watch_mode_cases)
        }


# 全局单例（按区域管理）
_case_services: Dict[str, CaseService] = {}


def get_case_service(region: str = "us-east-1") -> CaseService:
    global _case_services
    if region not in _case_services:
        _case_services[region] = CaseService(region=region)
    return _case_services[region]
