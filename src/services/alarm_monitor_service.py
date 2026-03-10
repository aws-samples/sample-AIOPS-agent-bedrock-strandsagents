"""告警监控服务 - 自动分析告警并发送通知"""
import threading
import time
from typing import Optional, Callable
from ..collectors.alarm_collector import AlarmCollector
from ..agents.alarm_analyzer import AlarmAnalyzerAgent


class AlarmMonitorService:
    """告警监控服务，定期检查告警并自动分析"""
    
    def __init__(self, region: str = "cn-north-1", sns_topic_arn: str = None):
        self.region = region
        self.sns_topic_arn = sns_topic_arn
        self.collector = AlarmCollector(region=region)
        self.analyzer: Optional[AlarmAnalyzerAgent] = None
        
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._check_interval = 60  # 检查间隔（秒）
        self._known_alarms = set()  # 已知的告警，避免重复分析
        self._analysis_results = []  # 分析结果历史
        self._on_new_alarm: Optional[Callable] = None
    
    def start(self, sns_topic_arn: str = None):
        """启动监控"""
        if self._running:
            return {"status": "already_running"}
        
        if sns_topic_arn:
            self.sns_topic_arn = sns_topic_arn
        
        # 延迟初始化 analyzer（避免启动时就加载模型）
        if not self.analyzer:
            self.analyzer = AlarmAnalyzerAgent(region=self.region)
        
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        
        return {"status": "started", "interval": self._check_interval}
    
    def stop(self):
        """停止监控"""
        self._running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=5)
        return {"status": "stopped"}
    
    def is_running(self) -> bool:
        return self._running
    
    def get_status(self) -> dict:
        return {
            "running": self._running,
            "region": self.region,
            "sns_topic_arn": self.sns_topic_arn,
            "check_interval": self._check_interval,
            "known_alarms_count": len(self._known_alarms),
            "analysis_count": len(self._analysis_results)
        }
    
    def get_analysis_history(self, limit: int = 20) -> list:
        """获取分析历史"""
        return self._analysis_results[-limit:]
    
    def analyze_alarm_now(self, alarm: dict) -> dict:
        """立即分析指定告警"""
        # 每次分析时重新创建 analyzer，确保使用最新配置
        self.analyzer = AlarmAnalyzerAgent(region=self.region)
        
        result = self.analyzer.analyze_alarm(alarm)
        
        # 如果配置了 SNS，发送通知
        if self.sns_topic_arn and result.get("success"):
            sns_result = self.analyzer.send_analysis_to_sns(
                alarm, result["analysis"], self.sns_topic_arn
            )
            result["sns_sent"] = sns_result.get("success", False)
            result["sns_message_id"] = sns_result.get("message_id")
        
        # 保存到历史
        result["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
        self._analysis_results.append(result)
        
        return result
    
    def _monitor_loop(self):
        """监控循环"""
        while self._running:
            try:
                self._check_alarms()
            except Exception as e:
                print(f"告警检查失败: {e}")
            
            # 等待下一次检查，使用 Event.wait 支持快速退出
            if self._stop_event.wait(timeout=self._check_interval):
                break
    
    def _check_alarms(self):
        """检查告警状态"""
        # 获取当前告警中的告警
        alarming = self.collector.get_alarms_by_state("ALARM")
        
        for alarm in alarming:
            alarm_id = alarm["arn"]
            
            # 检查是否是新告警
            if alarm_id not in self._known_alarms:
                self._known_alarms.add(alarm_id)
                
                # 分析新告警
                print(f"发现新告警: {alarm['name']}")
                result = self.analyze_alarm_now(alarm)
                
                if self._on_new_alarm:
                    self._on_new_alarm(alarm, result)
        
        # 清理已恢复的告警
        current_alarm_ids = {a["arn"] for a in alarming}
        self._known_alarms = self._known_alarms & current_alarm_ids


# 全局单例
_monitor_instance: Optional[AlarmMonitorService] = None


def get_monitor_service(region: str = "cn-north-1") -> AlarmMonitorService:
    """获取监控服务单例"""
    global _monitor_instance
    if _monitor_instance is None or _monitor_instance.region != region:
        _monitor_instance = AlarmMonitorService(region=region)
    return _monitor_instance
