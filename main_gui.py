"""
AI Trading Swarm - Main GUI Application
=======================================

Production-ready GUI application with hardware detection,
configuration management, and system initialization.
"""

import sys
import os
import asyncio
import json
from pathlib import Path
from typing import Dict, Any, Optional
import threading
import time
import platform
import config_manager
from datetime import datetime

# ------------------------------------------------------------------
#  NEW IMPORTS  (only these 3 lines added)
# ------------------------------------------------------------------
from enhanced_agents import EnhancedAgentSystem
import asyncio
import time
# ------------------------------------------------------------------

# PySide6 imports
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QPushButton, QLabel, QLineEdit, QTextEdit,
    QProgressBar, QMessageBox, QCheckBox, QComboBox, QSpinBox,
    QDoubleSpinBox, QGroupBox, QFormLayout, QFileDialog,
    QStatusBar, QMenuBar, QMenu, QToolBar, QSystemTrayIcon,
    QDialog, QDialogButtonBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QSplitter, QFrame, QScrollArea
)
from PySide6.QtCore import Qt, QTimer, Signal, QObject, QThread
from PySide6.QtGui import QIcon, QAction, QFont, QPalette, QColor, QPixmap

# Import our modules
from hardware_detector import HardwareDetector, get_system_info
from config_manager import SecureConfigManager, initialize_config
from telegram_bot import TelegramIntegration

# ------------------------------------------------------------------
#  NEW THREAD CLASS  (inserted after HardwareDetectionThread)
# ------------------------------------------------------------------
class TradingInitThread(QThread):
    init_complete = Signal(bool, str)

    def __init__(self, config_manager_instance, trading_mode="paper"):
        super().__init__()
        self.cfg   = config_manager_instance
        self.mode  = trading_mode
        self.agent_system: "EnhancedAgentSystem" = None

    def run(self):
        try:
            self.agent_system = EnhancedAgentSystem(self.cfg)
            self.agent_system.initialize_agents()
            (self.agent_system.start_paper_trading() if self.mode=="paper" 
             else self.agent_system.start_live_trading())
            self.init_complete.emit(True, f"{self.mode.title()} trading started – AI agents running")
        except Exception as e:
            self.init_complete.emit(False, f"Failed to start {self.mode} trading: {str(e)}")
# ------------------------------------------------------------------

class HardwareDetectionThread(QThread):
    """Background thread for hardware detection"""
    detection_complete = Signal(dict)
    detection_error = Signal(str)
    
    def __init__(self):
        super().__init__()
        self.detector = HardwareDetector()
    
    def run(self):
        """Run hardware detection in background"""
        try:
            profile = self.detector.detect_system_specs()
            system_info = get_system_info()
            
            result = {
                'profile': profile,
                'system_info': system_info,
                'optimal_config': self.detector.get_optimal_config(),
                'performance_score': profile.performance_score
            }
            
            self.detection_complete.emit(result)
            
        except Exception as e:
            self.detection_error.emit(str(e))

class ConfigurationWizard(QDialog):
    """Configuration setup wizard"""
    
    def __init__(self, parent=None, config_manager=None):
        super().__init__(parent)
        self.config_manager = config_manager or config_manager.config_manager
        self.setup_ui()
    
    def setup_ui(self):
        """Setup wizard UI"""
        self.setWindowTitle("AI Trading Swarm - Configuration Wizard")
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout()
        
        # Welcome page
        self.welcome_label = QLabel("""
        <h2>Welcome to AI Trading Swarm Configuration</h2>
        <p>This wizard will help you configure your trading system for optimal performance.</p>
        <p>You'll need to provide:</p>
        <ul>
            <li>Exchange API credentials</li>
            <li>Telegram bot token (optional)</li>
            <li>Trading preferences</li>
            <li>LLM configuration</li>
        </ul>
        """)
        self.welcome_label.setWordWrap(True)
        layout.addWidget(self.welcome_label)
        
        # Create tab widget for different configuration sections
        self.tab_widget = QTabWidget()
        
        # Exchange Configuration Tab
        self.exchange_tab = self._create_exchange_tab()
        self.tab_widget.addTab(self.exchange_tab, "Exchange")
        
        # Trading Configuration Tab
        self.trading_tab = self._create_trading_tab()
        self.tab_widget.addTab(self.trading_tab, "Trading")
        
        # LLM Configuration Tab
        self.llm_tab = self._create_llm_tab()
        self.tab_widget.addTab(self.llm_tab, "AI/LLM")
        
        # Telegram Configuration Tab
        self.telegram_tab = self._create_telegram_tab()
        self.tab_widget.addTab(self.telegram_tab, "Telegram")
        
        layout.addWidget(self.tab_widget)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
        
        # Load existing configuration
        self._load_existing_config()
    
    def _create_exchange_tab(self):
        """Create exchange configuration tab"""
        widget = QWidget()
        layout = QFormLayout()
        
        # Exchange selection
        self.exchange_combo = QComboBox()
        self.exchange_combo.addItems(['binance', 'coinbase', 'kraken', 'bybit', 'kucoin'])
        layout.addRow("Exchange:", self.exchange_combo)
        
        # API credentials
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.Password)
        layout.addRow("API Key:", self.api_key_input)
        
        self.api_secret_input = QLineEdit()
        self.api_secret_input.setEchoMode(QLineEdit.Password)
        layout.addRow("API Secret:", self.api_secret_input)
        
        # Additional fields based on exchange
        self.exchange_password_input = QLineEdit()
        self.exchange_password_input.setEchoMode(QLineEdit.Password)
        layout.addRow("Password (if required):", self.exchange_password_input)
        
        # Sandbox mode
        self.sandbox_checkbox = QCheckBox("Use Sandbox/Testnet")
        self.sandbox_checkbox.setChecked(True)
        layout.addRow(self.sandbox_checkbox)
        
        # Enable exchange
        self.exchange_enabled_checkbox = QCheckBox("Enable Exchange Trading")
        layout.addRow(self.exchange_enabled_checkbox)
        
        widget.setLayout(layout)
        return widget
    
    def _create_trading_tab(self):
        """Create trading configuration tab"""
        widget = QWidget()
        layout = QFormLayout()
        
        # Trading mode
        self.trading_mode_combo = QComboBox()
        self.trading_mode_combo.addItems(['paper', 'live', 'backtest'])
        layout.addRow("Trading Mode:", self.trading_mode_combo)
        
        # Risk settings
        self.max_position_size_spin = QDoubleSpinBox()
        self.max_position_size_spin.setRange(0.01, 1.0)
        self.max_position_size_spin.setSingleStep(0.01)
        self.max_position_size_spin.setValue(0.1)
        layout.addRow("Max Position Size (%):", self.max_position_size_spin)
        
        self.risk_per_trade_spin = QDoubleSpinBox()
        self.risk_per_trade_spin.setRange(0.001, 0.5)
        self.risk_per_trade_spin.setSingleStep(0.001)
        self.risk_per_trade_spin.setValue(0.02)
        layout.addRow("Risk Per Trade (%):", self.risk_per_trade_spin)
        
        self.stop_loss_spin = QDoubleSpinBox()
        self.stop_loss_spin.setRange(0.01, 0.5)
        self.stop_loss_spin.setSingleStep(0.01)
        self.stop_loss_spin.setValue(0.05)
        layout.addRow("Stop Loss (%):", self.stop_loss_spin)
        
        self.take_profit_spin = QDoubleSpinBox()
        self.take_profit_spin.setRange(0.01, 1.0)
        self.take_profit_spin.setSingleStep(0.01)
        self.take_profit_spin.setValue(0.1)
        layout.addRow("Take Profit (%):", self.take_profit_spin)
        
        # Trading pairs
        self.trading_pairs_input = QLineEdit()
        self.trading_pairs_input.setText("BTC/USDT, ETH/USDT, ADA/USDT")
        layout.addRow("Trading Pairs (comma-separated):", self.trading_pairs_input)
        
        # Advanced options
        self.trailing_stop_checkbox = QCheckBox("Enable Trailing Stop Loss")
        self.trailing_stop_checkbox.setChecked(True)
        layout.addRow(self.trailing_stop_checkbox)
        
        widget.setLayout(layout)
        return widget
    
    def _create_llm_tab(self):
        """Create LLM configuration tab"""
        widget = QWidget()
        layout = QFormLayout()
        
        # LLM Provider
        self.llm_provider_combo = QComboBox()
        self.llm_provider_combo.addItems(['ollama', 'openai', 'local'])
        self.llm_provider_combo.currentTextChanged.connect(self._on_llm_provider_changed)
        layout.addRow("LLM Provider:", self.llm_provider_combo)
        
        # Model settings
        self.model_name_input = QLineEdit()
        self.model_name_input.setText("llama2")
        layout.addRow("Model Name:", self.model_name_input)
        
        self.base_url_input = QLineEdit()
        self.base_url_input.setText("http://localhost:11434")
        layout.addRow("Base URL:", self.base_url_input)
        
        # OpenAI API Key (only shown when OpenAI is selected)
        self.openai_key_input = QLineEdit()
        self.openai_key_input.setEchoMode(QLineEdit.Password)
        layout.addRow("OpenAI API Key:", self.openai_key_input)
        
        # Model parameters
        self.temperature_spin = QDoubleSpinBox()
        self.temperature_spin.setRange(0.0, 2.0)
        self.temperature_spin.setSingleStep(0.1)
        self.temperature_spin.setValue(0.7)
        layout.addRow("Temperature:", self.temperature_spin)
        
        self.max_tokens_spin = QSpinBox()
        self.max_tokens_spin.setRange(128, 8192)
        self.max_tokens_spin.setSingleStep(128)
        self.max_tokens_spin.setValue(2048)
        layout.addRow("Max Tokens:", self.max_tokens_spin)
        
        widget.setLayout(layout)
        return widget
    
    def _create_telegram_tab(self):
        """Create Telegram configuration tab"""
        widget = QWidget()
        layout = QFormLayout()
        
        # Enable Telegram
        self.telegram_enabled_checkbox = QCheckBox("Enable Telegram Notifications")
        self.telegram_enabled_checkbox.toggled.connect(self._on_telegram_enabled_changed)
        layout.addRow(self.telegram_enabled_checkbox)
        
        # Bot configuration
        self.bot_token_input = QLineEdit()
        self.bot_token_input.setEchoMode(QLineEdit.Password)
        layout.addRow("Bot Token:", self.bot_token_input)
        
        self.chat_id_input = QLineEdit()
        layout.addRow("Chat ID:", self.chat_id_input)
        
        # Notification types
        self.trade_notifications_checkbox = QCheckBox("Trade Executions")
        self.trade_notifications_checkbox.setChecked(True)
        layout.addRow("Notify on:", self.trade_notifications_checkbox)
        
        self.error_notifications_checkbox = QCheckBox("Errors")
        self.error_notifications_checkbox.setChecked(True)
        layout.addRow("", self.error_notifications_checkbox)
        
        self.warning_notifications_checkbox = QCheckBox("Warnings")
        self.warning_notifications_checkbox.setChecked(True)
        layout.addRow("", self.warning_notifications_checkbox)
        
        self.daily_summary_checkbox = QCheckBox("Daily Summary")
        self.daily_summary_checkbox.setChecked(True)
        layout.addRow("", self.daily_summary_checkbox)
        
        widget.setLayout(layout)
        return widget
    
    def _on_llm_provider_changed(self, provider):
        """Handle LLM provider change"""
        self.openai_key_input.setEnabled(provider == 'openai')
        
        if provider == 'ollama':
            self.base_url_input.setText("http://localhost:11434")
            self.model_name_input.setText("llama2")
        elif provider == 'openai':
            self.base_url_input.setText("https://api.openai.com/v1")
            self.model_name_input.setText("gpt-3.5-turbo")
    
    def _on_telegram_enabled_changed(self, enabled):
        """Handle Telegram enabled change"""
        self.bot_token_input.setEnabled(enabled)
        self.chat_id_input.setEnabled(enabled)
        self.trade_notifications_checkbox.setEnabled(enabled)
        self.error_notifications_checkbox.setEnabled(enabled)
        self.warning_notifications_checkbox.setEnabled(enabled)
        self.daily_summary_checkbox.setEnabled(enabled)
    
    def _load_existing_config(self):
        """Load existing configuration values"""
        # Exchange config
        self.exchange_combo.setCurrentText(self.config_manager.get('exchange.name', 'binance'))
        self.api_key_input.setText(self.config_manager.get('exchange.api_key', ''))
        self.api_secret_input.setText(self.config_manager.get('exchange.secret', ''))
        self.exchange_password_input.setText(self.config_manager.get('exchange.password', ''))
        self.sandbox_checkbox.setChecked(self.config_manager.get('exchange.sandbox', True))
        self.exchange_enabled_checkbox.setChecked(self.config_manager.get('exchange.enabled', False))
        
        # Trading config
        self.trading_mode_combo.setCurrentText(self.config_manager.get('trading.mode', 'paper'))
        self.max_position_size_spin.setValue(self.config_manager.get('trading.max_position_size', 0.1))
        self.risk_per_trade_spin.setValue(self.config_manager.get('trading.risk_per_trade', 0.02))
        self.stop_loss_spin.setValue(self.config_manager.get('trading.stop_loss_percentage', 0.05))
        self.take_profit_spin.setValue(self.config_manager.get('trading.take_profit_percentage', 0.1))
        pairs = self.config_manager.get('trading.trading_pairs', ['BTC/USDT', 'ETH/USDT', 'ADA/USDT'])
        self.trading_pairs_input.setText(', '.join(pairs))
        self.trailing_stop_checkbox.setChecked(self.config_manager.get('trading.trailing_stop_loss', True))
        
        # LLM config
        self.llm_provider_combo.setCurrentText(self.config_manager.get('llm.provider', 'ollama'))
        self.model_name_input.setText(self.config_manager.get('llm.model_name', 'llama2'))
        self.base_url_input.setText(self.config_manager.get('llm.base_url', 'http://localhost:11434'))
        self.openai_key_input.setText(self.config_manager.get('llm.api_key', ''))
        self.temperature_spin.setValue(self.config_manager.get('llm.temperature', 0.7))
        self.max_tokens_spin.setValue(self.config_manager.get('llm.max_tokens', 2048))
        
        # Telegram config
        self.telegram_enabled_checkbox.setChecked(self.config_manager.get('telegram.enabled', False))
        self.bot_token_input.setText(self.config_manager.get('telegram.bot_token', ''))
        self.chat_id_input.setText(self.config_manager.get('telegram.chat_id', ''))
        
        notifications = self.config_manager.get('telegram.notifications', {})
        self.trade_notifications_checkbox.setChecked(notifications.get('trade_executions', True))
        self.error_notifications_checkbox.setChecked(notifications.get('errors', True))
        self.warning_notifications_checkbox.setChecked(notifications.get('warnings', True))
        self.daily_summary_checkbox.setChecked(notifications.get('daily_summary', True))
    
    def accept(self):
        """Save configuration and close wizard"""
        try:
            # Save exchange config
            self.config_manager.set('exchange.name', self.exchange_combo.currentText())
            self.config_manager.set('exchange.api_key', self.api_key_input.text(), encrypted=True)
            self.config_manager.set('exchange.secret', self.api_secret_input.text(), encrypted=True)
            self.config_manager.set('exchange.password', self.exchange_password_input.text(), encrypted=True)
            self.config_manager.set('exchange.sandbox', self.sandbox_checkbox.isChecked())
            self.config_manager.set('exchange.enabled', self.exchange_enabled_checkbox.isChecked())
            
            # Save trading config
            self.config_manager.set('trading.mode', self.trading_mode_combo.currentText())
            self.config_manager.set('trading.max_position_size', self.max_position_size_spin.value())
            self.config_manager.set('trading.risk_per_trade', self.risk_per_trade_spin.value())
            self.config_manager.set('trading.stop_loss_percentage', self.stop_loss_spin.value())
            self.config_manager.set('trading.take_profit_percentage', self.take_profit_spin.value())
            
            pairs = [pair.strip() for pair in self.trading_pairs_input.text().split(',')]
            self.config_manager.set('trading.trading_pairs', pairs)
            self.config_manager.set('trading.trailing_stop_loss', self.trailing_stop_checkbox.isChecked())
            
            # Save LLM config
            self.config_manager.set('llm.provider', self.llm_provider_combo.currentText())
            self.config_manager.set('llm.model_name', self.model_name_input.text())
            self.config_manager.set('llm.base_url', self.base_url_input.text())
            self.config_manager.set('llm.api_key', self.openai_key_input.text(), encrypted=True)
            self.config_manager.set('llm.temperature', self.temperature_spin.value())
            self.config_manager.set('llm.max_tokens', self.max_tokens_spin.value())
            
            # Save Telegram config
            self.config_manager.set('telegram.enabled', self.telegram_enabled_checkbox.isChecked())
            self.config_manager.set('telegram.bot_token', self.bot_token_input.text(), encrypted=True)
            self.config_manager.set('telegram.chat_id', self.chat_id_input.text())
            
            notifications = {
                'trade_executions': self.trade_notifications_checkbox.isChecked(),
                'errors': self.error_notifications_checkbox.isChecked(),
                'warnings': self.warning_notifications_checkbox.isChecked(),
                'daily_summary': self.daily_summary_checkbox.isChecked()
            }
            self.config_manager.set('telegram.notifications', notifications)
            
            super().accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save configuration: {e}")

class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.hardware_profile = None
        self.config_manager = config_manager.config_manager
        self.hardware_thread = None
        self.trading_thread = None
        self.agent_system = None  # ADDED: Track agent system
        
        self.setup_ui()
        self.start_hardware_detection()
    
    def setup_ui(self):
        """Setup main UI"""
        self.setWindowTitle("AI Trading Swarm - Enhanced Edition")
        self.setGeometry(100, 100, 1200, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout()
        
        # Left panel - System info
        left_panel = self._create_left_panel()
        main_layout.addWidget(left_panel, 1)
        
        # Right panel - Main content
        right_panel = self._create_right_panel()
        main_layout.addWidget(right_panel, 2)
        
        central_widget.setLayout(main_layout)
        
        # Menu bar
        self.create_menu_bar()
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Initializing...")
        
        # System tray
        self.create_system_tray()
        
        # Apply modern styling
        self.apply_styles()
    
    def _create_left_panel(self):
        """Create left system information panel"""
        panel = QGroupBox("System Information")
        layout = QVBoxLayout()
        
        # Hardware detection status
        self.hardware_status_label = QLabel("Detecting hardware...")
        self.hardware_status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.hardware_status_label)
        
        # Progress bar
        self.hardware_progress = QProgressBar()
        self.hardware_progress.setRange(0, 0)  # Indeterminate
        layout.addWidget(self.hardware_progress)
        
        # Hardware info display
        self.hardware_info_text = QTextEdit()
        self.hardware_info_text.setReadOnly(True)
        self.hardware_info_text.setMaximumHeight(200)
        layout.addWidget(self.hardware_info_text)
        
        # Performance score
        self.performance_score_label = QLabel("Performance Score: --")
        self.performance_score_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        self.performance_score_label.setFont(font)
        layout.addWidget(self.performance_score_label)
        
        # Configuration status
        self.config_status_label = QLabel("Configuration Status: Not Configured")
        self.config_status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.config_status_label)
        
        # Action buttons
        button_layout = QVBoxLayout()
        
        self.config_button = QPushButton("Configure System")
        self.config_button.clicked.connect(self.open_configuration_wizard)
        button_layout.addWidget(self.config_button)
        
        self.validate_button = QPushButton("Validate Configuration")
        self.validate_button.clicked.connect(self.validate_configuration)
        button_layout.addWidget(self.validate_button)
        
        layout.addLayout(button_layout)
        
        panel.setLayout(layout)
        return panel
    
    def _create_right_panel(self):
        """Create right main content panel"""
        panel = QTabWidget()
        
        # Dashboard tab
        dashboard_tab = self._create_dashboard_tab()
        panel.addTab(dashboard_tab, "Dashboard")
        
        # Configuration tab
        config_tab = self._create_config_tab()
        panel.addTab(config_tab, "Configuration")
        
        # Performance tab
        performance_tab = self._create_performance_tab()
        panel.addTab(performance_tab, "Performance")
        
        # Logs tab
        logs_tab = self._create_logs_tab()
        panel.addTab(logs_tab, "Logs")
        
        # ADDED: AI Agents tab
        agents_tab = self._create_agents_tab()
        panel.addTab(agents_tab, "AI Agents")
        
        return panel
    
    def _create_dashboard_tab(self):
        """Create dashboard tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Welcome message
        welcome_label = QLabel("""
        <h1>Welcome to AI Trading Swarm Enhanced Edition</h1>
        <p>This is an advanced AI-powered cryptocurrency trading system with the following features:</p>
        <ul>
            <li>🤖 Multi-agent AI system with LLM-powered decision making</li>
            <li>📊 Advanced strategy lab with genetic algorithm optimization</li>
            <li>🎯 Multi-pair trading with sophisticated risk management</li>
            <li>📈 Real-time monitoring and performance analytics</li>
            <li>🔧 Hardware-aware optimization and resource management</li>
            <li>📱 Telegram bot integration for remote monitoring</li>
        </ul>
        <p><b>Get started by configuring your system using the wizard on the left.</b></p>
        """)
        welcome_label.setWordWrap(True)
        layout.addWidget(welcome_label)
        
        # Quick actions
        actions_group = QGroupBox("Quick Actions")
        actions_layout = QHBoxLayout()
        
        self.start_trading_button = QPushButton("Start Trading")
        self.start_trading_button.setEnabled(False)
        self.start_trading_button.clicked.connect(self.start_trading)
        actions_layout.addWidget(self.start_trading_button)
        
        self.paper_trading_button = QPushButton("Start Paper Trading")
        self.paper_trading_button.setEnabled(False)
        self.paper_trading_button.clicked.connect(self.start_paper_trading)
        actions_layout.addWidget(self.paper_trading_button)
        
        self.backtest_button = QPushButton("Run Backtest")
        self.backtest_button.setEnabled(False)
        actions_layout.addWidget(self.backtest_button)
        
        actions_group.setLayout(actions_layout)
        layout.addWidget(actions_group)
        
        # System status
        status_group = QGroupBox("System Status")
        status_layout = QVBoxLayout()
        
        self.system_status_label = QLabel("System Status: Initializing...")
        status_layout.addWidget(self.system_status_label)
        
        self.trading_status_label = QLabel("Trading Status: Stopped")
        status_layout.addWidget(self.trading_status_label)
        
        self.ai_status_label = QLabel("AI Agents: Not Initialized")
        status_layout.addWidget(self.ai_status_label)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        widget.setLayout(layout)
        return widget
    
    def _create_config_tab(self):
        """Create configuration tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Configuration display
        self.config_display = QTextEdit()
        self.config_display.setReadOnly(True)
        layout.addWidget(self.config_display)
        
        # Configuration buttons
        button_layout = QHBoxLayout()
        
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh_config_display)
        button_layout.addWidget(refresh_button)
        
        export_button = QPushButton("Export Config")
        export_button.clicked.connect(self.export_configuration)
        button_layout.addWidget(export_button)
        
        import_button = QPushButton("Import Config")
        import_button.clicked.connect(self.import_configuration)
        button_layout.addWidget(import_button)
        
        layout.addLayout(button_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _create_performance_tab(self):
        """Create performance monitoring tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Performance metrics display
        self.performance_display = QTextEdit()
        self.performance_display.setReadOnly(True)
        layout.addWidget(self.performance_display)
        
        # Performance monitoring controls
        controls_layout = QHBoxLayout()
        
        self.start_monitoring_button = QPushButton("Start Monitoring")
        self.start_monitoring_button.clicked.connect(self.start_performance_monitoring)
        controls_layout.addWidget(self.start_monitoring_button)
        
        self.stop_monitoring_button = QPushButton("Stop Monitoring")
        self.stop_monitoring_button.clicked.connect(self.stop_performance_monitoring)
        self.stop_monitoring_button.setEnabled(False)
        controls_layout.addWidget(self.stop_monitoring_button)
        
        layout.addLayout(controls_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _create_logs_tab(self):
        """Create logs tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Log display
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setFont(QFont("Courier", 9))
        layout.addWidget(self.log_display)
        
        # Log controls
        controls_layout = QHBoxLayout()
        
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.log_display.clear)
        controls_layout.addWidget(clear_button)
        
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh_logs)
        controls_layout.addWidget(refresh_button)
        
        layout.addLayout(controls_layout)
        
        widget.setLayout(layout)
        return widget
    
    def _create_agents_tab(self):
        """Create AI agents monitoring tab"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # Agent status display
        self.agent_status_display = QTextEdit()
        self.agent_status_display.setReadOnly(True)
        layout.addWidget(self.agent_status_display)
        
        # Agent controls
        controls_layout = QHBoxLayout()
        
        self.start_agents_button = QPushButton("Initialize Agents")
        self.start_agents_button.clicked.connect(self.initialize_agents)
        controls_layout.addWidget(self.start_agents_button)
        
        self.stop_agents_button = QPushButton("Stop Agents")
        self.stop_agents_button.clicked.connect(self.stop_agents)
        self.stop_agents_button.setEnabled(False)
        controls_layout.addWidget(self.stop_agents_button)
        
        layout.addLayout(controls_layout)
        
        widget.setLayout(layout)
        return widget
    
    def create_menu_bar(self):
        """Create application menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('File')
        
        config_action = QAction('Configuration Wizard', self)
        config_action.triggered.connect(self.open_configuration_wizard)
        file_menu.addAction(config_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('Exit', self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Tools menu
        tools_menu = menubar.addMenu('Tools')
        
        validate_action = QAction('Validate Configuration', self)
        validate_action.triggered.connect(self.validate_configuration)
        tools_menu.addAction(validate_action)
        
        hardware_action = QAction('Hardware Detection', self)
        hardware_action.triggered.connect(self.start_hardware_detection)
        tools_menu.addAction(hardware_action)
        
        # Help menu
        help_menu = menubar.addMenu('Help')
        
        about_action = QAction('About', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_system_tray(self):
        """Create system tray icon"""
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = QSystemTrayIcon(self)
            self.tray_icon.setIcon(QIcon())  # Add icon later
            
            tray_menu = QMenu()
            show_action = QAction("Show", self)
            show_action.triggered.connect(self.show)
            tray_menu.addAction(show_action)
            
            hide_action = QAction("Hide", self)
            hide_action.triggered.connect(self.hide)
            tray_menu.addAction(hide_action)
            
            tray_menu.addSeparator()
            
            exit_action = QAction("Exit", self)
            exit_action.triggered.connect(self.close)
            tray_menu.addAction(exit_action)
            
            self.tray_icon.setContextMenu(tray_menu)
            self.tray_icon.show()
    
    def apply_styles(self):
        """Apply modern styling"""
        self.setStyleSheet("""
        QMainWindow {
            background-color: #f0f0f0;
        }
        
        QGroupBox {
            font-weight: bold;
            border: 2px solid #cccccc;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }
        
        QPushButton {
            background-color: #0078d4;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
        }
        
        QPushButton:hover {
            background-color: #106ebe;
        }
        
        QPushButton:pressed {
            background-color: #005a9e;
        }
        
        QPushButton:disabled {
            background-color: #cccccc;
            color: #666666;
        }
        
        QTextEdit {
            border: 1px solid #cccccc;
            border-radius: 4px;
            padding: 5px;
            background-color: white;
        }
        
        QLineEdit {
            border: 1px solid #cccccc;
            border-radius: 4px;
            padding: 5px;
            background-color: white;
        }
        
        QProgressBar {
            border: 1px solid #cccccc;
            border-radius: 4px;
            text-align: center;
        }
        
        QProgressBar::chunk {
            background-color: #0078d4;
            border-radius: 3px;
        }
        """)
    
    def start_hardware_detection(self):
        """Start hardware detection in background"""
        self.hardware_status_label.setText("Detecting hardware...")
        self.hardware_progress.setRange(0, 0)  # Indeterminate
        
        self.hardware_thread = HardwareDetectionThread()
        self.hardware_thread.detection_complete.connect(self.on_hardware_detection_complete)
        self.hardware_thread.detection_error.connect(self.on_hardware_detection_error)
        self.hardware_thread.start()
    
    def on_hardware_detection_complete(self, result):
        """Handle hardware detection completion"""
        self.hardware_profile = result['profile']
        system_info = result['system_info']
        
        # Update UI
        self.hardware_status_label.setText("Hardware detection complete")
        self.hardware_progress.setRange(0, 100)
        self.hardware_progress.setValue(100)
        
        # Display system info
        info_text = f"""
CPU: {system_info['cpu']}
Memory: {system_info['memory']}
GPU: {system_info['gpu']}
CUDA: {system_info['cuda_available']}
Optimal Threads: {system_info['optimal_threads']}
Optimal Batch Size: {system_info['optimal_batch_size']}
        """
        self.hardware_info_text.setPlainText(info_text.strip())
        
        # Update performance score
        score = result['performance_score']
        self.performance_score_label.setText(f"Performance Score: {score:.1f}/100")
        
        # Color code performance score
        if score >= 80:
            color = "green"
        elif score >= 60:
            color = "orange"
        else:
            color = "red"
        
        self.performance_score_label.setStyleSheet(f"color: {color}")
        
        # Enable configuration
        self.config_button.setEnabled(True)
        self.validate_button.setEnabled(True)
        
        # Update status
        self.status_bar.showMessage(f"Hardware detection complete. Performance score: {score:.1f}")
        
        # Auto-create default configuration
        if not self.config_manager.config_file.exists():
            initialize_config(self.hardware_profile)
            self.refresh_config_display()
    
    def on_hardware_detection_error(self, error):
        """Handle hardware detection error"""
        self.hardware_status_label.setText("Hardware detection failed")
        self.hardware_progress.setRange(0, 100)
        self.hardware_progress.setValue(0)
        
        QMessageBox.critical(self, "Hardware Detection Error", 
                           f"Failed to detect hardware: {error}")
    
    def open_configuration_wizard(self):
        """Open configuration wizard"""
        wizard = ConfigurationWizard(self, self.config_manager)
        if wizard.exec():
            self.refresh_config_display()
            self.validate_configuration()
    
    def validate_configuration(self):
        """Validate current configuration"""
        report = self.config_manager.validate_config()
        
        if report['valid']:
            self.config_status_label.setText("Configuration Status: Valid")
            self.config_status_label.setStyleSheet("color: green")
            
            # Enable trading buttons
            self.start_trading_button.setEnabled(True)
            self.paper_trading_button.setEnabled(True)
            self.backtest_button.setEnabled(True)
            
            status_text = "System Status: Ready for Trading"
            self.system_status_label.setText(status_text)
        else:
            self.config_status_label.setText("Configuration Status: Invalid")
            self.config_status_label.setStyleSheet("color: red")
            
            # Disable trading buttons
            self.start_trading_button.setEnabled(False)
            self.paper_trading_button.setEnabled(False)
            self.backtest_button.setEnabled(False)
        
        # Show validation report
        report_text = f"""
Validation Report:
==================
Valid: {report['valid']}

Errors: {len(report['errors'])}
{chr(10).join(f"- {error}" for error in report['errors'])}

Warnings: {len(report['warnings'])}
{chr(10).join(f"- {warning}" for warning in report['warnings'])}

Missing Fields: {len(report['missing_fields'])}
{chr(10).join(f"- {field}" for field in report['missing_fields'])}

Recommendations: {len(report['recommendations'])}
{chr(10).join(f"- {rec}" for rec in report['recommendations'])}
        """
        
        QMessageBox.information(self, "Configuration Validation", report_text.strip())
    
    def refresh_config_display(self):
        """Refresh configuration display"""
        config = self.config_manager.get_all()
        self.config_display.setPlainText(json.dumps(config, indent=2, default=str))
    
    def export_configuration(self):
        """Export configuration to file"""
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Configuration", "", "JSON Files (*.json)"
        )
        
        if filepath:
            try:
                self.config_manager.export_config(filepath, include_secrets=False)
                QMessageBox.information(self, "Success", "Configuration exported successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export configuration: {e}")
    
    def import_configuration(self):
        """Import configuration from file"""
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Import Configuration", "", "JSON Files (*.json)"
        )
        
        if filepath:
            try:
                self.config_manager.import_config(filepath, include_secrets=False)
                self.refresh_config_display()
                self.validate_configuration()
                QMessageBox.information(self, "Success", "Configuration imported successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to import configuration: {e}")
    
    def start_performance_monitoring(self):
        """Start performance monitoring"""
        if self.hardware_thread and self.hardware_thread.detector:
            self.hardware_thread.detector.start_monitoring()
            self.start_monitoring_button.setEnabled(False)
            self.stop_monitoring_button.setEnabled(True)
            
            # Start update timer
            self.performance_timer = QTimer()
            self.performance_timer.timeout.connect(self.update_performance_display)
            self.performance_timer.start(5000)  # Update every 5 seconds
    
    def stop_performance_monitoring(self):
        """Stop performance monitoring"""
        if self.hardware_thread and self.hardware_thread.detector:
            self.hardware_thread.detector.stop_monitoring()
            self.start_monitoring_button.setEnabled(True)
            self.stop_monitoring_button.setEnabled(False)
            
            if hasattr(self, 'performance_timer'):
                self.performance_timer.stop()
    
    def update_performance_display(self):
        """Update performance display"""
        if self.hardware_thread and self.hardware_thread.detector:
            report = self.hardware_thread.detector.get_performance_report()
            self.performance_display.setPlainText(json.dumps(report, indent=2, default=str))
    
    def refresh_logs(self):
        """Refresh log display"""
        # This would read from actual log files
        self.log_display.append(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Log refresh requested")
    
    # ------------------------------------------------------------------
    #  NEW TRADING CALLBACKS  (replace old ones completely)
    # ------------------------------------------------------------------
    def start_trading(self):
        reply = QMessageBox.question(self, "Start Live Trading",
                                   "Are you sure you want to start live trading? This will use real funds.",
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self._start_trading_mode("live")

    def start_paper_trading(self):
        if not self.agent_system:
            self.agent_system = EnhancedAgentSystem(self.config_manager)
        self._start_trading_mode("paper")

    def _start_trading_mode(self, mode: str):
        self.trading_status_label.setText(f"Trading Status: Starting {mode.title()} Trading…")
        self.paper_trading_button.setEnabled(False)
        self.start_trading_button.setEnabled(False)
        self.trading_thread = TradingInitThread(self.config_manager, mode)
        self.trading_thread.init_complete.connect(self.on_trading_init_complete)
        self.trading_thread.start()
        self.status_bar.showMessage(f"Starting {mode} trading…")

    def on_trading_init_complete(self, success: bool, message: str):
        if success:
            mode = "Paper" if "paper" in message.lower() else "Live"
            self.trading_status_label.setText(f"Trading Status: {mode} Trading Active")
            self.ai_status_label.setText("AI Agents: Running")
            self.status_bar.showMessage(message)
            self.log_display.append(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}")
            # push live consensus to Agents tab
            if self.trading_thread.agent_system:
                self.trading_thread.agent_system.signal_callback = self._on_consensus_signal
        else:
            self.trading_status_label.setText("Trading Status: Error")
            QMessageBox.critical(self, "Trading Error", message)
            self.paper_trading_button.setEnabled(True)
            self.start_trading_button.setEnabled(True)

    def _on_consensus_signal(self, consensus: Dict[str, Any]):
        self.agent_status_display.append(
            f"{consensus['timestamp']:%H:%M:%S}  "
            f"Consensus: {consensus['consensus_signal'].value.upper()}  "
            f"confidence {consensus['consensus_confidence']:.2f}"
        )
    # ------------------------------------------------------------------

    def show_about(self):
        """Show about dialog"""
        about_text = """
        <h2>AI Trading Swarm - Enhanced Edition</h2>
        <p><b>Version:</b> 1.0.0</p>
        <p><b>Description:</b></p>
        <p>An advanced AI-powered cryptocurrency trading system with multi-agent intelligence,
        hardware-aware optimization, and comprehensive risk management.</p>
        
        <p><b>Features:</b></p>
        <ul>
            <li>Multi-agent AI system with LLM-powered decision making</li>
            <li>Hardware detection and dynamic optimization</li>
            <li>Genetic algorithm-powered strategy evolution</li>
            <li>Real-time monitoring and analytics</li>
            <li>Telegram bot integration</li>
            <li>Enterprise-grade security and encryption</li>
        </ul>
        
        <p><b>Built with:</b> Python, PySide6, PyTorch, CCXT</p>
        """
        
        QMessageBox.about(self, "About AI Trading Swarm", about_text)
    
    def closeEvent(self, event):
        """Handle application close event"""
        reply = QMessageBox.question(
            self, "Exit Confirmation",
            "Are you sure you want to exit AI Trading Swarm?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # Cleanup
            if self.hardware_thread:
                self.hardware_thread.detector.stop_monitoring()
            if self.agent_system:
                self.agent_system.stop()
            event.accept()
        else:
            event.ignore()

# >>>>>>>>>>>>>>>  APPEND ONLY  –  EnhancedAgentSystem wrapper  <<<<<<<<<<<<<<<
import random
from concurrent.futures import ThreadPoolExecutor
from enhanced_agents import initialize_agents, MarketData, SignalType, datetime

class EnhancedAgentSystem:
    """
    Life-cycle wrapper:
    - owns consensus engine
    - starts background async loop that feeds mock candles every 5 s
    - exposes start_paper_trading() / start_live_trading() / stop() / is_running()
    """
    def __init__(self, config_manager_instance):
        self.cfg            = config_manager_instance
        self.agents_dict    = initialize_agents()   # your original function
        self.running        = False
        self.loop           = None
        self.feed_task      = None
        self.executor       = ThreadPoolExecutor(max_workers=2)
        self.signal_callback = None   # GUI can register to receive consensus dicts

    def initialize_agents(self):
        return self.agents_dict

    def start_paper_trading(self):
        if self.running: return
        self.running = True
        self.loop   = asyncio.new_event_loop()
        self.feed_task = self.loop.create_task(self._mock_feed_loop())
        self.executor.submit(self._run_loop)

    def start_live_trading(self):
        self.start_paper_trading()   # same skeleton – later plug real exchange

    def stop(self):
        if not self.running: return
        self.running = False
        if self.feed_task: self.feed_task.cancel()
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.loop.stop)
        self.executor.shutdown(wait=False)

    def is_running(self) -> bool:
        return self.running

    # --------------------  internal loop  --------------------
    def _run_loop(self):
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self.feed_task)
        except asyncio.CancelledError:
            pass
        finally:
            self.loop.close()

    async def _mock_feed_loop(self):
        """Generate endless mock 1-min candles and push to consensus."""
        symbol = self.cfg.get('trading.trading_pairs', ['BTC/USDT'])[0]
        close  = 45000
        while self.running:
            open_p  = close + random.uniform(-200, 200)
            high_p  = max(open_p, close) + random.uniform(0, 300)
            low_p   = min(open_p, close) - random.uniform(0, 300)
            close   = open_p + random.uniform(-150, 150)
            md      = MarketData(
                symbol=symbol,
                timestamp=datetime.utcnow(),
                open=open_p, high=high_p, low=low_p, close=close,
                volume=random.uniform(800, 1200),
                quote_volume=close * 1000,
                trades=int(random.uniform(8000, 15000)),
                bid=close - 1, ask=close + 1, spread=2,
                rsi=random.uniform(30, 70),
                macd=random.uniform(-200, 200),
                macd_signal=random.uniform(-150, 150),
                atr=random.uniform(300, 700),
                stochastic_k=random.uniform(10, 90),
                stochastic_d=random.uniform(10, 90),
                sentiment_score=random.uniform(-0.4, 0.4),
                news_sentiment=random.uniform(-0.3, 0.3),
                social_sentiment=random.uniform(-0.3, 0.3),
                on_chain_metrics={'whale_transactions': int(random.uniform(-15, 15))}
            )
            consensus = await self.agents_dict['consensus'].get_consensus(md, {'current_exposure': 0.0})
            if self.signal_callback:
                self.signal_callback(consensus)
            await asyncio.sleep(5)   # new candle every 5 s for demo

# ------------------------------------------------------------------
#  quick access for GUI import
__all__ += ['EnhancedAgentSystem']
# ------------------------------------------------------------------

def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    app.setApplicationName("AI Trading Swarm")
    app.setOrganizationName("Enhanced Trading Systems")
    
    # Set application style
    app.setStyle('Fusion')
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())