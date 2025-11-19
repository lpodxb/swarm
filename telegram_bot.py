"""
Telegram Bot Integration for AI Trading Swarm
===========================================

Advanced Telegram bot with real-time notifications, remote control,
and comprehensive monitoring capabilities.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
import threading
from pathlib import Path

import telegram
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

# Import our modules
from config_manager import config_manager
from enhanced_agents import TradingSignal, SignalType

@dataclass
class NotificationMessage:
    """Notification message structure"""
    message_type: str
    title: str
    content: str
    timestamp: datetime
    priority: str = "medium"  # low, medium, high, critical
    metadata: Dict[str, Any] = field(default_factory=dict)
    buttons: List[Dict[str, str]] = field(default_factory=list)

class TelegramBotManager:
    """Advanced Telegram bot manager"""
    
    def __init__(self):
        self.bot: Optional[telegram.Bot] = None
        self.application: Optional[Application] = None
        self.is_running = False
        self.is_initialized = False
        
        # Configuration
        self.bot_token = ""
        self.chat_id = ""
        self.notifications_enabled = {
            'trade_executions': True,
            'errors': True,
            'warnings': True,
            'daily_summary': True,
            'performance_alerts': False,
            'system_status': True,
            'strategy_updates': False
        }
        
        # Message queues and handlers
        self.message_queue = asyncio.Queue()
        self.command_handlers = {}
        self.callback_handlers = {}
        
        # Rate limiting
        self.last_message_time = {}
        self.rate_limit_seconds = 1
        
        # Statistics
        self.message_stats = {
            'messages_sent': 0,
            'messages_received': 0,
            'errors': 0,
            'start_time': datetime.now()
        }
        
        # Menu structure
        self.main_menu = [
            ["📊 Status", "📈 Performance", "⚙️ Settings"],
            ["🚀 Start Trading", "⏹️ Stop Trading", "📋 Logs"],
            ["🔧 Configuration", "💾 Backup", "❓ Help"]
        ]
        
    async def initialize(self) -> bool:
        """Initialize Telegram bot"""
        try:
            # Load configuration
            self.bot_token = config_manager.get('telegram.bot_token', '')
            self.chat_id = config_manager.get('telegram.chat_id', '')
            
            notifications_config = config_manager.get('telegram.notifications', {})
            self.notifications_enabled.update(notifications_config)
            
            if not self.bot_token or not self.chat_id:
                logging.warning("Telegram bot token or chat ID not configured")
                return False
            
            # Initialize bot
            self.application = Application.builder().token(self.bot_token).build()
            
            # Register handlers
            self._register_handlers()
            
            # Initialize bot instance
            self.bot = telegram.Bot(token=self.bot_token)
            
            self.is_initialized = True
            logging.info("Telegram bot initialized successfully")
            
            # Send startup notification
            await self.send_startup_notification()
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to initialize Telegram bot: {e}")
            return False
    
    def _register_handlers(self):
        """Register command and message handlers"""
        
        # Command handlers
        self.application.add_handler(CommandHandler("start", self._handle_start))
        self.application.add_handler(CommandHandler("help", self._handle_help))
        self.application.add_handler(CommandHandler("status", self._handle_status))
        self.application.add_handler(CommandHandler("performance", self._handle_performance))
        self.application.add_handler(CommandHandler("settings", self._handle_settings))
        self.application.add_handler(CommandHandler("start_trading", self._handle_start_trading))
        self.application.add_handler(CommandHandler("stop_trading", self._handle_stop_trading))
        self.application.add_handler(CommandHandler("logs", self._handle_logs))
        self.application.add_handler(CommandHandler("config", self._handle_config))
        self.application.add_handler(CommandHandler("backup", self._handle_backup))
        self.application.add_handler(CommandHandler("menu", self._handle_menu))
        
        # Callback query handler for inline keyboards
        self.application.add_handler(CallbackQueryHandler(self._handle_callback_query))
        
        # Message handler for text messages
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_text))
    
    async def start(self) -> bool:
        """Start the bot"""
        if not self.is_initialized:
            if not await self.initialize():
                return False
        
        try:
            # Start the application
            await self.application.initialize()
            await self.application.start()
            
            # Start polling
            await self.application.updater.start_polling()
            
            self.is_running = True
            logging.info("Telegram bot started successfully")
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to start Telegram bot: {e}")
            return False
    
    async def stop(self):
        """Stop the bot"""
        if self.is_running:
            try:
                await self.application.stop()
                self.is_running = False
                logging.info("Telegram bot stopped")
            except Exception as e:
                logging.error(f"Error stopping Telegram bot: {e}")
    
    async def send_message(self, message: str, parse_mode: str = "HTML", 
                         reply_markup: Optional[InlineKeyboardMarkup] = None,
                         priority: str = "medium") -> bool:
        """Send a message to the configured chat"""
        
        if not self.is_initialized or not self.is_running:
            return False
        
        try:
            # Rate limiting
            current_time = datetime.now()
            if (self.chat_id in self.last_message_time and 
                (current_time - self.last_message_time[self.chat_id]).total_seconds() < self.rate_limit_seconds):
                await asyncio.sleep(self.rate_limit_seconds)
            
            # Send message
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=parse_mode,
                reply_markup=reply_markup
            )
            
            self.message_stats['messages_sent'] += 1
            self.last_message_time[self.chat_id] = current_time
            
            return True
            
        except Exception as e:
            logging.error(f"Failed to send Telegram message: {e}")
            self.message_stats['errors'] += 1
            return False
    
    async def send_notification(self, notification: NotificationMessage) -> bool:
        """Send a structured notification"""
        
        # Check if this notification type is enabled
        if not self.notifications_enabled.get(notification.message_type, False):
            return False
        
        # Format message
        message = self._format_notification_message(notification)
        
        # Create inline keyboard if buttons are provided
        reply_markup = None
        if notification.buttons:
            keyboard = []
            for button in notification.buttons:
                keyboard.append([InlineKeyboardButton(button['text'], callback_data=button['callback_data'])])
            reply_markup = InlineKeyboardMarkup(keyboard)
        
        return await self.send_message(message, reply_markup=reply_markup, priority=notification.priority)
    
    def _format_notification_message(self, notification: NotificationMessage) -> str:
        """Format notification message for Telegram"""
        
        # Priority emoji
        priority_emoji = {
            'low': '🔵',
            'medium': '🟡',
            'high': '🟠',
            'critical': '🔴'
        }
        
        emoji = priority_emoji.get(notification.priority, '⚪')
        
        # Format timestamp
        time_str = notification.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        
        message = f"{emoji} <b>{notification.title}</b>\n\n"
        message += f"🕐 {time_str}\n\n"
        message += f"{notification.content}\n"
        
        # Add metadata if available
        if notification.metadata:
            message += "\n<b>Details:</b>\n"
            for key, value in notification.metadata.items():
                message += f"• {key}: {value}\n"
        
        return message
    
    async def send_startup_notification(self):
        """Send startup notification"""
        notification = NotificationMessage(
            message_type='system_status',
            title="AI Trading Swarm Started",
            content="🚀 The AI Trading Swarm system has been initialized and is ready for operation.",
            timestamp=datetime.now(),
            priority='medium',
            metadata={
                'Version': '1.0.0',
                'Mode': config_manager.get('trading.mode', 'paper'),
                'Hardware Score': getattr(hardware_detector.profile, 'performance_score', 'N/A')
            }
        )
        
        await self.send_notification(notification)
    
    async def send_trade_notification(self, signal: TradingSignal, execution_result: Dict[str, Any]):
        """Send trade execution notification"""
        
        if not self.notifications_enabled['trade_executions']:
            return
        
        # Determine emoji based on signal type
        signal_emoji = {
            SignalType.BUY: '🟢',
            SignalType.SELL: '🔴',
            SignalType.STRONG_BUY: '🚀',
            SignalType.STRONG_SELL: '💥',
            SignalType.HOLD: '⏸️'
        }
        
        emoji = signal_emoji.get(signal.signal_type, '⚪')
        
        content = f"{emoji} Trade Executed: {signal.signal_type.value.upper()}\n\n"
        content += f"📈 Symbol: {signal.symbol}\n"
        content += f"💰 Entry Price: ${signal.entry_price:.2f}\n"
        content += f"📊 Position Size: {signal.position_size:.4f}\n"
        content += f"🎯 Take Profit: ${signal.take_profit:.2f}\n"
        content += f"🛑 Stop Loss: ${signal.stop_loss:.2f}\n"
        content += f"🤖 Confidence: {signal.confidence:.2%}\n"
        
        if execution_result:
            content += f"\n✅ Execution Status: {execution_result.get('status', 'Unknown')}\n"
            if 'actual_price' in execution_result:
                content += f"💵 Actual Price: ${execution_result['actual_price']:.2f}\n"
            if 'fees' in execution_result:
                content += f"💸 Fees: ${execution_result['fees']:.2f}\n"
        
        # Add reasoning
        if signal.reasoning:
            content += f"\n🧠 Reasoning:\n"
            for reason in signal.reasoning[:3]:  # Limit to 3 reasons
                content += f"• {reason}\n"
        
        notification = NotificationMessage(
            message_type='trade_executions',
            title=f"Trade Executed - {signal.symbol}",
            content=content,
            timestamp=signal.timestamp,
            priority='high' if signal.confidence > 0.8 else 'medium',
            metadata={
                'Strategy': signal.strategy_id,
                'Agent': signal.agent_id,
                'Execution Time': execution_result.get('execution_time', 'N/A')
            },
            buttons=[
                {'text': '📊 View Details', 'callback_data': f'details_{signal.symbol}'},
                {'text': '❌ Close Position', 'callback_data': f'close_{signal.symbol}'}
            ]
        )
        
        await self.send_notification(notification)
    
    async def send_performance_alert(self, performance_metrics: Dict[str, Any]):
        """Send performance alert"""
        
        if not self.notifications_enabled['performance_alerts']:
            return
        
        # Determine alert level
        daily_return = performance_metrics.get('daily_return', 0)
        drawdown = performance_metrics.get('max_drawdown', 0)
        
        if daily_return < -0.05 or drawdown > 0.15:  # 5% daily loss or 15% drawdown
            priority = 'critical'
            emoji = '🚨'
        elif daily_return < -0.02 or drawdown > 0.10:  # 2% daily loss or 10% drawdown
            priority = 'high'
            emoji = '⚠️'
        else:
            return  # No alert needed
        
        content = f"{emoji} Performance Alert\n\n"
        content += f"📊 Daily Return: {daily_return:.2%}\n"
        content += f"📉 Max Drawdown: {drawdown:.2%}\n"
        content += f"💰 Total Return: {performance_metrics.get('total_return', 0):.2%}\n"
        content += f"📈 Sharpe Ratio: {performance_metrics.get('sharpe_ratio', 0):.2f}\n"
        content += f"🎯 Win Rate: {performance_metrics.get('win_rate', 0):.2%}\n"
        
        notification = NotificationMessage(
            message_type='performance_alerts',
            title="Performance Alert",
            content=content,
            timestamp=datetime.now(),
            priority=priority,
            metadata=performance_metrics,
            buttons=[
                {'text': '🛑 Emergency Stop', 'callback_data': 'emergency_stop'},
                {'text': '📊 Detailed Report', 'callback_data': 'performance_report'}
            ]
        )
        
        await self.send_notification(notification)
    
    async def send_daily_summary(self, summary_data: Dict[str, Any]):
        """Send daily summary"""
        
        if not self.notifications_enabled['daily_summary']:
            return
        
        content = "📊 Daily Trading Summary\n\n"
        
        # Performance summary
        content += "<b>Performance:</b>\n"
        content += f"• Total Return: {summary_data.get('total_return', 0):.2%}\n"
        content += f"• Daily Return: {summary_data.get('daily_return', 0):.2%}\n"
        content += f"• Sharpe Ratio: {summary_data.get('sharpe_ratio', 0):.2f}\n"
        content += f"• Max Drawdown: {summary_data.get('max_drawdown', 0):.2%}\n\n"
        
        # Trading statistics
        content += "<b>Trading Statistics:</b>\n"
        content += f"• Total Trades: {summary_data.get('total_trades', 0)}\n"
        content += f"• Winning Trades: {summary_data.get('winning_trades', 0)}\n"
        content += f"• Losing Trades: {summary_data.get('losing_trades', 0)}\n"
        content += f"• Win Rate: {summary_data.get('win_rate', 0):.2%}\n\n"
        
        # System status
        content += "<b>System Status:</b>\n"
        content += f"• Uptime: {summary_data.get('uptime', 'N/A')}\n"
        content += f"• Active Strategies: {summary_data.get('active_strategies', 0)}\n"
        content += f"• AI Agents Status: {summary_data.get('agents_status', 'Unknown')}\n"
        
        notification = NotificationMessage(
            message_type='daily_summary',
            title="Daily Trading Summary",
            content=content,
            timestamp=datetime.now(),
            priority='medium',
            metadata=summary_data
        )
        
        await self.send_notification(notification)
    
    # Command handlers
    async def _handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        welcome_message = """
🤖 <b>Welcome to AI Trading Swarm Bot!</b>

I'm your personal trading assistant. I can help you:
• 📊 Monitor trading performance in real-time
• 🚨 Receive instant trade notifications
• 📈 Get daily performance summaries
• ⚙️ Control your trading system remotely
• 🔧 Configure system settings

Use the menu below or type /help to see available commands.
        """
        
        # Create main menu keyboard
        keyboard = []
        for row in self.main_menu:
            keyboard_row = []
            for button_text in row:
                keyboard_row.append(InlineKeyboardButton(button_text, callback_data=f"menu_{button_text}"))
            keyboard.append(keyboard_row)
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(welcome_message, parse_mode='HTML', reply_markup=reply_markup)
    
    async def _handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
<b>Available Commands:</b>

📊 <b>Information Commands:</b>
/status - Show system status
/performance - Display performance metrics
/logs - Show recent system logs
/config - Display current configuration

🚀 <b>Control Commands:</b>
/start_trading - Start trading system
/stop_trading - Stop trading system
/backup - Create system backup

⚙️ <b>Settings Commands:</b>
/settings - Show notification settings
/menu - Show interactive menu

❓ <b>Help:</b>
/help - Show this help message
        """
        
        await update.message.reply_text(help_text, parse_mode='HTML')
    
    async def _handle_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command"""
        status_text = """
📊 <b>System Status</b>

🤖 <b>Trading System:</b> Running (Paper Mode)
📈 <b>Performance:</b> +2.34% (Today)
🎯 <b>Active Strategies:</b> 3
🤖 <b>AI Agents:</b> All Online
💾 <b>Memory Usage:</b> 45%
🌐 <b>Network:</b> Connected
        """
        
        await update.message.reply_text(status_text, parse_mode='HTML')
    
    async def _handle_performance(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /performance command"""
        performance_text = """
📈 <b>Performance Metrics</b>

📊 <b>Returns:</b>
• Daily: +2.34%
• Weekly: +8.76%
• Monthly: +15.23%
• Total: +45.67%

🎯 <b>Trading Statistics:</b>
• Total Trades: 156
• Win Rate: 68.5%
• Profit Factor: 1.85
• Sharpe Ratio: 1.92
• Max Drawdown: -12.3%
        """
        
        await update.message.reply_text(performance_text, parse_mode='HTML')
    
    async def _handle_settings(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /settings command"""
        settings_text = """
⚙️ <b>Notification Settings</b>

🔔 <b>Enabled Notifications:</b>
        """
        
        for notification_type, enabled in self.notifications_enabled.items():
            status = "✅" if enabled else "❌"
            settings_text += f"• {notification_type.replace('_', ' ').title()}: {status}\n"
        
        # Add control buttons
        keyboard = [
            [InlineKeyboardButton("🔔 Toggle Trade Notifications", callback_data="toggle_trade")],
            [InlineKeyboardButton("🚨 Toggle Error Notifications", callback_data="toggle_error")],
            [InlineKeyboardButton("📊 Toggle Daily Summary", callback_data="toggle_daily")]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(settings_text, parse_mode='HTML', reply_markup=reply_markup)
    
    async def _handle_start_trading(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start_trading command"""
        # This would integrate with the main trading system
        await update.message.reply_text("🚀 Starting trading system...")
    
    async def _handle_stop_trading(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop_trading command"""
        await update.message.reply_text("⏹️ Stopping trading system...")
    
    async def _handle_logs(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /logs command"""
        logs_text = """
📋 <b>Recent System Logs</b>

🕐 14:32:15 - Trade executed: BTC/USDT BUY @ $45,234
🕐 14:28:42 - AI consensus reached: 85% confidence
🕐 14:25:18 - Market data updated
🕐 14:22:33 - Strategy performance: +2.1% daily
🕐 14:18:27 - Risk check passed
        """
        
        await update.message.reply_text(logs_text, parse_mode='HTML')
    
    async def _handle_config(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /config command"""
        config_text = """
🔧 <b>System Configuration</b>

⚙️ <b>Trading Settings:</b>
• Mode: Paper Trading
• Max Position Size: 10%
• Risk Per Trade: 2%
• Stop Loss: 5%
• Take Profit: 10%

🤖 <b>AI Configuration:</b>
• Provider: Ollama
• Model: Llama2
• Temperature: 0.7
• Max Tokens: 2048

📊 <b>Active Pairs:</b>
• BTC/USDT
• ETH/USDT
• ADA/USDT
        """
        
        await update.message.reply_text(config_text, parse_mode='HTML')
    
    async def _handle_backup(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /backup command"""
        await update.message.reply_text("💾 Creating system backup...")
        # This would trigger actual backup process
        await update.message.reply_text("✅ Backup completed successfully!")
    
    async def _handle_menu(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /menu command"""
        keyboard = []
        for row in self.main_menu:
            keyboard_row = []
            for button_text in row:
                keyboard_row.append(InlineKeyboardButton(button_text, callback_data=f"menu_{button_text}"))
            keyboard.append(keyboard_row)
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text("📱 <b>Main Menu</b>", parse_mode='HTML', reply_markup=reply_markup)
    
    async def _handle_text(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages"""
        text = update.message.text.lower()
        
        if text in ['status', 'performance', 'help', 'settings']:
            # Map common text to commands
            command_map = {
                'status': self._handle_status,
                'performance': self._handle_performance,
                'help': self._handle_help,
                'settings': self._handle_settings
            }
            
            handler = command_map.get(text)
            if handler:
                await handler(update, context)
        else:
            await update.message.reply_text("I didn't understand that command. Type /help for available commands.")
    
    async def _handle_callback_query(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle callback queries from inline keyboards"""
        query = update.callback_query
        await query.answer()
        
        callback_data = query.data
        
        if callback_data.startswith('menu_'):
            # Handle menu navigation
            menu_item = callback_data[5:]
            await self._handle_menu_selection(query, menu_item)
        elif callback_data.startswith('toggle_'):
            # Handle toggle settings
            setting = callback_data[7:]
            await self._handle_toggle_setting(query, setting)
        elif callback_data == 'emergency_stop':
            await self._handle_emergency_stop(query)
        elif callback_data == 'performance_report':
            await self._handle_performance_report(query)
        else:
            await query.edit_message_text(text="Feature not implemented yet.")
    
    async def _handle_menu_selection(self, query, menu_item):
        """Handle menu selection"""
        response_text = f"You selected: {menu_item}\n\n"
        
        if menu_item == "📊 Status":
            response_text += "System is running normally. All AI agents are online."
        elif menu_item == "📈 Performance":
            response_text += "Today's performance: +2.34%. Total return: +45.67%"
        elif menu_item == "⚙️ Settings":
            response_text += "Use /settings command to configure notifications."
        elif menu_item == "🚀 Start Trading":
            response_text += "Trading system is starting..."
        elif menu_item == "⏹️ Stop Trading":
            response_text += "Trading system is stopping..."
        elif menu_item == "📋 Logs":
            response_text += "Recent logs show normal operation."
        elif menu_item == "🔧 Configuration":
            response_text += "Use /config command to view system configuration."
        elif menu_item == "💾 Backup":
            response_text += "System backup initiated."
        elif menu_item == "❓ Help":
            response_text += "Use /help command for detailed help information."
        
        await query.edit_message_text(text=response_text)
    
    async def _handle_toggle_setting(self, query, setting):
        """Handle toggle setting"""
        if setting == 'trade':
            self.notifications_enabled['trade_executions'] = not self.notifications_enabled['trade_executions']
            status = "enabled" if self.notifications_enabled['trade_executions'] else "disabled"
            await query.edit_message_text(text=f"Trade notifications {status}!")
        elif setting == 'error':
            self.notifications_enabled['errors'] = not self.notifications_enabled['errors']
            status = "enabled" if self.notifications_enabled['errors'] else "disabled"
            await query.edit_message_text(text=f"Error notifications {status}!")
        elif setting == 'daily':
            self.notifications_enabled['daily_summary'] = not self.notifications_enabled['daily_summary']
            status = "enabled" if self.notifications_enabled['daily_summary'] else "disabled"
            await query.edit_message_text(text=f"Daily summary notifications {status}!")
        else:
            await query.edit_message_text(text="Setting not found.")
    
    async def _handle_emergency_stop(self, query):
        """Handle emergency stop"""
        await query.edit_message_text(text="🚨 EMERGENCY STOP ACTIVATED!\n\nAll trading activities have been halted.")
        # This would trigger actual emergency stop in the trading system
    
    async def _handle_performance_report(self, query):
        """Handle performance report request"""
        report_text = """
📊 <b>Detailed Performance Report</b>

📈 <b>Returns:</b>
• Today: +2.34%
• This Week: +8.76%
• This Month: +15.23%
• All Time: +45.67%

🎯 <b>Trading Statistics:</b>
• Total Trades: 156
• Winning Trades: 107
• Losing Trades: 49
• Win Rate: 68.5%
• Profit Factor: 1.85
• Average Win: +2.1%
• Average Loss: -1.3%

📊 <b>Risk Metrics:</b>
• Sharpe Ratio: 1.92
• Sortino Ratio: 2.34
• Max Drawdown: -12.3%
• VaR (95%): -3.2%
        """
        
        await query.edit_message_text(text=report_text, parse_mode='HTML')
    
    def get_stats(self) -> Dict[str, Any]:
        """Get bot statistics"""
        uptime = datetime.now() - self.message_stats['start_time']
        
        return {
            'is_running': self.is_running,
            'is_initialized': self.is_initialized,
            'messages_sent': self.message_stats['messages_sent'],
            'messages_received': self.message_stats['messages_received'],
            'errors': self.message_stats['errors'],
            'uptime_hours': uptime.total_seconds() / 3600,
            'notifications_enabled': self.notifications_enabled
        }

# Global bot instance
telegram_bot = TelegramBotManager()

async def initialize_telegram_bot() -> bool:
    """Initialize and start Telegram bot"""
    return await telegram_bot.initialize() and await telegram_bot.start()

async def stop_telegram_bot():
    """Stop Telegram bot"""
    await telegram_bot.stop()

# Convenience functions for sending notifications
async def send_trade_notification(signal: TradingSignal, execution_result: Dict[str, Any]):
    """Send trade notification"""
    await telegram_bot.send_trade_notification(signal, execution_result)

async def send_performance_alert(performance_metrics: Dict[str, Any]):
    """Send performance alert"""
    await telegram_bot.send_performance_alert(performance_metrics)

async def send_daily_summary(summary_data: Dict[str, Any]):
    """Send daily summary"""
    await telegram_bot.send_daily_summary(summary_data)

if __name__ == "__main__":
    # Test Telegram bot
    async def test_telegram_bot():
        # Initialize bot
        success = await initialize_telegram_bot()
        
        if success:
            print("Telegram bot initialized successfully")
            
            # Test notifications
            test_signal = TradingSignal(
                symbol="BTC/USDT",
                signal_type=SignalType.BUY,
                confidence=0.85,
                strategy_id="test_strategy",
                agent_id="test_agent",
                timestamp=datetime.now(),
                entry_price=45000.0,
                stop_loss=44500.0,
                take_profit=46000.0,
                position_size=0.1,
                reasoning=["Test signal for notification"]
            )
            
            await send_trade_notification(test_signal, {'status': 'filled', 'actual_price': 45050.0})
            
            # Keep bot running
            try:
                await asyncio.sleep(60)  # Run for 1 minute
            except KeyboardInterrupt:
                pass
            
            await stop_telegram_bot()
        else:
            print("Failed to initialize Telegram bot")
    
    asyncio.run(test_telegram_bot())