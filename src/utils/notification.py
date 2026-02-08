"""
推送通知模块
"""
import smtplib
import logging
from datetime import datetime, time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional
import asyncio
from dataclasses import dataclass

from ..config.settings import config
from ..data.database import get_db
from ..data.models import PushLog
from ..analysis import recommendation_engine, RecommendationItem

logger = logging.getLogger(__name__)

@dataclass
class PushMessage:
    """推送消息"""
    title: str
    content: str
    recipients: List[str]
    message_type: str = "email"  # email, wechat, sms

class EmailPusher:
    """邮件推送器"""
    
    def __init__(self):
        self.smtp_server = config.email.smtp_server
        self.smtp_port = config.email.smtp_port
        self.username = config.email.username
        self.password = config.email.password
    
    async def send_email(self, message: PushMessage) -> bool:
        """发送邮件"""
        try:
            # 创建邮件
            msg = MIMEMultipart()
            msg['From'] = self.username
            msg['To'] = ', '.join(message.recipients)
            msg['Subject'] = message.title
            
            # 添加邮件正文
            msg.attach(MIMEText(message.content, 'html', 'utf-8'))
            
            # 发送邮件
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            
            logger.info(f"邮件发送成功: {message.title}")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败: {e}")
            return False

class WeChatPusher:
    """微信推送器（需要企业微信API）"""
    
    def __init__(self):
        self.corp_id = getattr(config, 'wechat_corp_id', '')
        self.corp_secret = getattr(config, 'wechat_corp_secret', '')
        self.agent_id = getattr(config, 'wechat_agent_id', '')
        self.access_token = None
    
    async def get_access_token(self) -> Optional[str]:
        """获取微信访问令牌"""
        if not self.corp_id or not self.corp_secret:
            logger.warning("微信企业微信配置不完整")
            return None
        
        try:
            import httpx
            
            url = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={self.corp_id}&corpsecret={self.corp_secret}"
            
            async with httpx.AsyncClient() as client:
                response = await client.get(url)
                data = response.json()
                
                if data.get('errcode') == 0:
                    self.access_token = data.get('access_token')
                    return self.access_token
                else:
                    logger.error(f"获取微信access_token失败: {data}")
                    return None
                    
        except Exception as e:
            logger.error(f"获取微信access_token异常: {e}")
            return None
    
    async def send_message(self, message: PushMessage) -> bool:
        """发送微信消息"""
        try:
            access_token = await self.get_access_token()
            if not access_token:
                return False
            
            import httpx
            
            url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}"
            
            # 构造消息内容
            data = {
                "touser": "@all",  # 发送给所有人
                "msgtype": "textcard",
                "agentid": self.agent_id,
                "textcard": {
                    "title": message.title,
                    "description": message.content.replace('<br>', '\n'),
                    "url": "http://localhost:8501",  # 点击跳转到Web界面
                    "btntxt": "查看详情"
                },
                "safe": 0
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=data)
                result = response.json()
                
                if result.get('errcode') == 0:
                    logger.info("微信消息发送成功")
                    return True
                else:
                    logger.error(f"微信消息发送失败: {result}")
                    return False
                    
        except Exception as e:
            logger.error(f"微信消息发送异常: {e}")
            return False

class SMSPusher:
    """短信推送器（需要短信API）"""
    
    def __init__(self):
        self.api_key = getattr(config, 'sms_api_key', '')
        self.api_secret = getattr(config, 'sms_api_secret', '')
    
    async def send_sms(self, message: PushMessage) -> bool:
        """发送短信"""
        # TODO: 实现短信推送逻辑
        logger.info("短信推送功能待实现")
        return True

class NotificationService:
    """通知服务"""
    
    def __init__(self):
        self.email_pusher = EmailPusher()
        self.wechat_pusher = WeChatPusher()
        self.sms_pusher = SMSPusher()
        
        self.default_recipients = []
        if config.email.to_addr:
            self.default_recipients.append(config.email.to_addr)
    
    async def send_daily_recommendations(self, recommendations: List[RecommendationItem]) -> bool:
        """发送每日推荐"""
        if not recommendations:
            logger.info("没有推荐内容，跳过推送")
            return True
        
        try:
            # 生成推荐报告
            report = await recommendation_engine.generate_recommendation_report(recommendations)
            
            # 创建推送消息
            message = PushMessage(
                title=f"📊 股票推荐报告 - {datetime.now().strftime('%Y-%m-%d')}",
                content=self._format_email_content(report, recommendations),
                recipients=self.default_recipients,
                message_type="email"
            )
            
            # 发送邮件
            success = await self.email_pusher.send_email(message)
            
            # 如果启用了微信推送，也发送微信消息
            if config.email.to_addr:  # 简化判断，实际应该有单独的微信配置
                wechat_message = PushMessage(
                    title=f"今日推荐{len(recommendations)}只股票",
                    content=self._format_wechat_content(recommendations),
                    recipients=[],
                    message_type="wechat"
                )
                await self.wechat_pusher.send_message(wechat_message)
            
            # 记录推送日志
            await self._log_push_notification(message, success)
            
            return success
            
        except Exception as e:
            logger.error(f"发送每日推荐失败: {e}")
            return False
    
    def _format_email_content(self, report: str, recommendations: List[RecommendationItem]) -> str:
        """格式化邮件内容"""
        # 添加HTML格式
        html_content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
                .header {{ background-color: #f0f2f6; padding: 20px; border-radius: 5px; }}
                .recommendation {{ background-color: #fff; padding: 15px; margin: 10px 0; 
                                border-left: 4px solid #1f77b4; border: 1px solid #ddd; }}
                .strong {{ border-left-color: #ff6b6b; }}
                .stock-info {{ font-weight: bold; color: #333; }}
                .price-info {{ color: #666; margin: 5px 0; }}
                .reason-info {{ color: #444; font-size: 0.9em; }}
                .footer {{ margin-top: 30px; padding: 15px; background-color: #f8f9fa; 
                          border-radius: 5px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>📊 智能股票推荐报告</h2>
                <p>生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M')}</p>
            </div>
            
            <h3>🎯 今日推荐 ({len(recommendations)}只)</h3>
        """
        
        # 添加推荐详情
        for i, rec in enumerate(recommendations, 1):
            card_class = "strong" if rec.score >= 80 else ""
            
            html_content += f"""
            <div class="recommendation {card_class}">
                <div class="stock-info">
                    {i}. {rec.stock_name} ({rec.stock_code}) - {rec.recommendation}
                    <span style="color: {'#ff6b6b' if rec.score >= 80 else '#4ecdc4'};">
                        评分: {rec.score}
                    </span>
                </div>
                <div class="price-info">
                    推荐价格: ¥{rec.recommend_price:.2f} | 
                    目标价格: ¥{rec.target_price:.2f} | 
                    止损价格: ¥{rec.stop_loss_price:.2f} | 
                    建议仓位: {rec.position_size:.1%}
                </div>
                <div class="reason-info">
                    <strong>推荐理由:</strong> {'; '.join(rec.reasons[:2])}<br>
                    <strong>技术信号:</strong> {'; '.join(rec.signals[:2])}<br>
                    <strong>风险等级:</strong> {rec.risk_level} | 
                    <strong>策略:</strong> {rec.strategy_name}
                </div>
            </div>
            """
        
        # 添加页脚
        html_content += f"""
            <div class="footer">
                <p><strong>⚠️ 风险提示:</strong></p>
                <ul>
                    <li>投资有风险，入市需谨慎</li>
                    <li>建议分散投资，控制单一标的仓位</li>
                    <li>请及时止盈止损，控制风险</li>
                    <li>本推荐仅供参考，不构成投资建议</li>
                </ul>
                <p><em>本邮件由智能股票推荐系统自动发送</em></p>
            </div>
        </body>
        </html>
        """
        
        return html_content
    
    def _format_wechat_content(self, recommendations: List[RecommendationItem]) -> str:
        """格式化微信内容"""
        lines = [
            f"📊 今日股票推荐 ({datetime.now().strftime('%m月%d日')})",
            f"共推荐 {len(recommendations)} 只股票",
            ""
        ]
        
        for i, rec in enumerate(recommendations[:5], 1):  # 微信只显示前5只
            lines.extend([
                f"{i}. {rec.stock_name}({rec.stock_code})",
                f"   价格: ¥{rec.recommend_price:.2f} → ¥{rec.target_price:.2f}",
                f"   评分: {rec.score} | {rec.risk_level}",
                f"   理由: {rec.reasons[0] if rec.reasons else '技术分析'}",
                ""
            ])
        
        if len(recommendations) > 5:
            lines.append(f"...还有 {len(recommendations)-5} 只推荐")
        
        lines.extend([
            "📱 点击查看详情",
            "⚠️ 投资有风险，入市需谨慎"
        ])
        
        return '\n'.join(lines)
    
    async def send_market_alert(self, title: str, content: str) -> bool:
        """发送市场提醒"""
        try:
            message = PushMessage(
                title=f"🚨 市场提醒 - {title}",
                content=content,
                recipients=self.default_recipients,
                message_type="email"
            )
            
            success = await self.email_pusher.send_email(message)
            await self._log_push_notification(message, success)
            
            return success
            
        except Exception as e:
            logger.error(f"发送市场提醒失败: {e}")
            return False
    
    async def _log_push_notification(self, message: PushMessage, success: bool, 
                                  error_message: str = None) -> None:
        """记录推送日志"""
        try:
            with get_db() as db:
                push_log = PushLog(
                    push_date=datetime.now(),
                    push_type=message.message_type,
                    recipient=', '.join(message.recipients),
                    title=message.title,
                    content=message.content,
                    status='success' if success else 'failed',
                    error_message=error_message,
                    sent_at=datetime.now() if success else None
                )
                
                db.add(push_log)
                db.commit()
                
        except Exception as e:
            logger.error(f"记录推送日志失败: {e}")

# 全局通知服务实例
notification_service = NotificationService()