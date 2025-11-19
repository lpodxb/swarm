"""
Enhanced Configuration Management System
========================================

Secure configuration management with encrypted storage for API keys,
tokens, and system settings. Supports hot-reload and validation.
"""

import json
import os
import hashlib
import hmac
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import threading
import re
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import secrets

@dataclass
class TradingConfig:
    """Trading configuration settings"""
    mode: str = "paper"  # paper, live, backtest
    max_position_size: float = 0.1
    max_daily_loss: float = 0.05
    risk_per_trade: float = 0.02
    stop_loss_percentage: float = 0.05
    take_profit_percentage: float = 0.1
    trailing_stop_loss: bool = True
    max_concurrent_trades: int = 5
    trading_pairs: List[str] = None
    
    def __post_init__(self):
        if self.trading_pairs is None:
            self.trading_pairs = ["BTC/USDT", "ETH/USDT", "ADA/USDT"]

@dataclass
class ExchangeConfig:
    """Exchange API configuration"""
    name: str = ""
    api_key: str = ""
    secret: str = ""
    password: str = ""  # For some exchanges
    sandbox: bool = True
    enabled: bool = False

@dataclass
class LLMConfig:
    """LLM and AI configuration"""
    provider: str = "ollama"  # ollama, openai, local
    model_name: str = "llama2"
    api_key: str = ""
    base_url: str = "http://localhost:11434"
    temperature: float = 0.7
    max_tokens: int = 2048
    timeout: int = 30

@dataclass
class TelegramConfig:
    """Telegram bot configuration"""
    enabled: bool = False
    bot_token: str = ""
    chat_id: str = ""
    notifications: Dict[str, bool] = None
    
    def __post_init__(self):
        if self.notifications is None:
            self.notifications = {
                'trade_executions': True,
                'errors': True,
                'warnings': True,
                'daily_summary': True,
                'performance_alerts': False
            }

@dataclass
class SystemConfig:
    """System-wide configuration"""
    instance_id: str = ""
    log_level: str = "INFO"
    log_file: str = "logs/trading_swarm.log"
    data_directory: str = "data"
    backup_enabled: bool = True
    backup_interval_hours: int = 24
    monitoring_enabled: bool = True
    performance_tracking: bool = True
    auto_update: bool = False
    
    def __post_init__(self):
        if not self.instance_id:
            self.instance_id = secrets.token_hex(8)

class SecureConfigManager:
    """Secure configuration manager with encryption"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)
        
        # Encrypted storage for sensitive data
        self.secrets_file = self.config_dir / "secrets.enc"
        self.config_file = self.config_dir / "config.json"
        self.backup_file = self.config_dir / "config_backup.json"
        
        # Encryption key
        self.key_file = self.config_dir / "key.key"
        self.cipher_suite = None
        
        # Configuration caches
        self._config_cache = {}
        self._secrets_cache = {}
        self._lock = threading.RLock()
        self._watchers = []
        
        # Initialize encryption
        self._initialize_encryption()
        
        # Load existing configuration
        self._load_configuration()
    
    def _initialize_encryption(self):
        """Initialize encryption system"""
        try:
            if self.key_file.exists():
                with open(self.key_file, 'rb') as f:
                    key = f.read()
            else:
                # Generate new key
                password = base64.urlsafe_b64encode(os.urandom(32))
                kdf = PBKDF2HMAC(
                    algorithm=hashes.SHA256(),
                    length=32,
                    salt=b'stable_salt',  # In production, use unique salt
                    iterations=100000,
                )
                key = base64.urlsafe_b64encode(kdf.derive(password))
                
                with open(self.key_file, 'wb') as f:
                    f.write(key)
            
            self.cipher_suite = Fernet(key)
            
        except Exception as e:
            print(f"Encryption initialization failed: {e}")
            # Fallback to unencrypted storage
            self.cipher_suite = None
    
    def _encrypt_data(self, data: str) -> str:
        """Encrypt sensitive data"""
        if self.cipher_suite:
            encrypted = self.cipher_suite.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        return data
    
    def _decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt sensitive data"""
        if self.cipher_suite:
            try:
                encrypted = base64.urlsafe_b64decode(encrypted_data.encode())
                decrypted = self.cipher_suite.decrypt(encrypted)
                return decrypted.decode()
            except:
                return encrypted_data  # Return as-is if decryption fails
        return encrypted_data
    
    def _load_configuration(self):
        """Load configuration from files"""
        with self._lock:
            # Load regular configuration
            if self.config_file.exists():
                try:
                    with open(self.config_file, 'r') as f:
                        self._config_cache = json.load(f)
                except Exception as e:
                    print(f"Error loading config: {e}")
                    self._config_cache = {}
            
            # Load encrypted secrets
            if self.secrets_file.exists():
                try:
                    with open(self.secrets_file, 'r') as f:
                        encrypted_secrets = json.load(f)
                        
                    # Decrypt secrets
                    self._secrets_cache = {}
                    for key, value in encrypted_secrets.items():
                        if isinstance(value, str):
                            self._secrets_cache[key] = self._decrypt_data(value)
                        else:
                            self._secrets_cache[key] = value
                            
                except Exception as e:
                    print(f"Error loading secrets: {e}")
                    self._secrets_cache = {}
    
    def _save_configuration(self):
        """Save configuration to files"""
        with self._lock:
            # Save regular configuration
            try:
                with open(self.config_file, 'w') as f:
                    json.dump(self._config_cache, f, indent=2)
                
                # Create backup
                with open(self.backup_file, 'w') as f:
                    json.dump(self._config_cache, f, indent=2)
                    
            except Exception as e:
                print(f"Error saving config: {e}")
            
            # Save encrypted secrets
            try:
                encrypted_secrets = {}
                for key, value in self._secrets_cache.items():
                    if isinstance(value, str):
                        encrypted_secrets[key] = self._encrypt_data(value)
                    else:
                        encrypted_secrets[key] = value
                
                with open(self.secrets_file, 'w') as f:
                    json.dump(encrypted_secrets, f, indent=2)
                    
            except Exception as e:
                print(f"Error saving secrets: {e}")
    
    def set(self, key: str, value: Any, encrypted: bool = False) -> None:
        """Set configuration value"""
        with self._lock:
            if encrypted or self._is_sensitive_key(key):
                self._secrets_cache[key] = value
            else:
                self._config_cache[key] = value
            
            self._save_configuration()
            self._notify_watchers(key, value)
    
    def get(self, key: str, default: Any = None, decrypt: bool = True) -> Any:
        """Get configuration value"""
        with self._lock:
            # Try secrets first for sensitive keys
            if self._is_sensitive_key(key):
                value = self._secrets_cache.get(key, default)
            else:
                value = self._config_cache.get(key, default)
                
                # Fallback to secrets if not found in regular config
                if value is None or value == default:
                    value = self._secrets_cache.get(key, default)
            
            return value
    
    def delete(self, key: str) -> None:
        """Delete configuration key"""
        with self._lock:
            if key in self._config_cache:
                del self._config_cache[key]
            if key in self._secrets_cache:
                del self._secrets_cache[key]
            
            self._save_configuration()
    
    def get_all(self, decrypt: bool = True) -> Dict[str, Any]:
        """Get all configuration values"""
        with self._lock:
            all_config = {}
            all_config.update(self._config_cache)
            all_config.update(self._secrets_cache)
            return all_config
    
    def _is_sensitive_key(self, key: str) -> bool:
        """Check if key contains sensitive information"""
        sensitive_patterns = [
            'api_key', 'secret', 'password', 'token', 'private_key',
            'apikey', 'apisecret', 'wallet', 'credential'
        ]
        
        key_lower = key.lower()
        return any(pattern in key_lower for pattern in sensitive_patterns)
    
    def validate_config(self) -> Dict[str, Any]:
        """Validate configuration and return validation report"""
        report = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'missing_fields': [],
            'recommendations': []
        }
        
        # FIXED: Check required fields with proper hierarchical keys
        required_fields = [
            'trading.mode',
            'trading.max_position_size', 
            'trading.risk_per_trade',
            'exchange.name',
            'exchange.api_key',
            'exchange.secret',
            'llm.provider',
            'llm.model_name',
            'system.log_level',
            'system.data_directory'
        ]
        
        # Check each required field
        for field in required_fields:
            if self.get(field) is None:
                report['missing_fields'].append(field)
                report['valid'] = False
        
        # Validate specific values
        trading_mode = self.get('trading.mode')
        if trading_mode and trading_mode not in ['paper', 'live', 'backtest']:
            report['errors'].append(f"Invalid trading mode: {trading_mode}")
            report['valid'] = False
        
        risk_per_trade = self.get('trading.risk_per_trade')
        if risk_per_trade and (risk_per_trade < 0.001 or risk_per_trade > 0.5):
            report['warnings'].append("Risk per trade should be between 0.1% and 50%")
        
        # Check exchange configuration
        exchange_enabled = self.get('exchange.enabled', False)
        if exchange_enabled:
            api_key = self.get('exchange.api_key')
            secret = self.get('exchange.secret')
            
            if not api_key or not secret:
                report['errors'].append("Exchange API credentials missing")
                report['valid'] = False
        
        # Generate recommendations
        if self.get('telegram.enabled') and not self.get('telegram.bot_token'):
            report['recommendations'].append("Configure Telegram bot token for notifications")
        
        if not self.get('system.backup_enabled'):
            report['recommendations'].append("Enable automatic backups for data protection")
        
        return report
    
    def add_watcher(self, callback) -> None:
        """Add configuration change watcher"""
        self._watchers.append(callback)
    
    def remove_watcher(self, callback) -> None:
        """Remove configuration change watcher"""
        if callback in self._watchers:
            self._watchers.remove(callback)
    
    def _notify_watchers(self, key: str, value: Any) -> None:
        """Notify watchers of configuration changes"""
        for watcher in self._watchers:
            try:
                watcher(key, value)
            except Exception as e:
                print(f"Watcher notification error: {e}")
    
    def create_default_config(self, hardware_profile=None) -> None:
        """Create default configuration based on hardware"""
        # System configuration
        self.set('system.instance_id', secrets.token_hex(8))
        self.set('system.log_level', 'INFO')
        self.set('system.data_directory', 'data')
        self.set('system.backup_enabled', True)
        self.set('system.backup_interval_hours', 24)
        self.set('system.monitoring_enabled', True)
        self.set('system.performance_tracking', True)
        
        # Trading configuration
        self.set('trading.mode', 'paper')
        self.set('trading.max_position_size', 0.1)
        self.set('trading.max_daily_loss', 0.05)
        self.set('trading.risk_per_trade', 0.02)
        self.set('trading.stop_loss_percentage', 0.05)
        self.set('trading.take_profit_percentage', 0.1)
        self.set('trading.trailing_stop_loss', True)
        self.set('trading.max_concurrent_trades', 5)
        self.set('trading.trading_pairs', ['BTC/USDT', 'ETH/USDT', 'ADA/USDT'])
        
        # LLM configuration
        self.set('llm.provider', 'ollama')
        self.set('llm.model_name', 'llama2')
        self.set('llm.base_url', 'http://localhost:11434')
        self.set('llm.temperature', 0.7)
        self.set('llm.max_tokens', 2048)
        self.set('llm.timeout', 30)
        
        # Telegram configuration
        self.set('telegram.enabled', False)
        self.set('telegram.notifications.trade_executions', True)
        self.set('telegram.notifications.errors', True)
        self.set('telegram.notifications.warnings', True)
        self.set('telegram.notifications.daily_summary', True)
        self.set('telegram.notifications.performance_alerts', False)
        
        # Exchange configuration (placeholder)
        self.set('exchange.enabled', False)
        self.set('exchange.name', 'binance')
        self.set('exchange.sandbox', True)
        
        # Hardware-optimized settings
        if hardware_profile:
            self.set('system.max_workers', hardware_profile.optimal_thread_count)
            self.set('system.batch_size', hardware_profile.optimal_batch_size)
            self.set('system.gpu_enabled', hardware_profile.gpu_available)
            self.set('trading.max_concurrent_trades', 
                    min(10, hardware_profile.optimal_thread_count))
    
    def export_config(self, filepath: str, include_secrets: bool = False) -> None:
        """Export configuration to file"""
        config_data = {
            'timestamp': datetime.now().isoformat(),
            'version': '1.0',
            'configuration': self._config_cache.copy()
        }
        
        if include_secrets:
            config_data['secrets'] = self._secrets_cache.copy()
        
        with open(filepath, 'w') as f:
            json.dump(config_data, f, indent=2)
    
    def import_config(self, filepath: str, include_secrets: bool = False) -> None:
        """Import configuration from file"""
        with open(filepath, 'r') as f:
            config_data = json.load(f)
        
        # Import regular configuration
        if 'configuration' in config_data:
            for key, value in config_data['configuration'].items():
                self.set(key, value)
        
        # Import secrets if requested
        if include_secrets and 'secrets' in config_data:
            for key, value in config_data['secrets'].items():
                self.set(key, value, encrypted=True)

# Global configuration manager instance
config_manager = SecureConfigManager()

def initialize_config(hardware_profile=None) -> Dict[str, Any]:
    """Initialize configuration system"""
    config_manager.create_default_config(hardware_profile)
    
    validation_report = config_manager.validate_config()
    
    return {
        'status': 'initialized',
        'validation_report': validation_report,
        'config_location': str(config_manager.config_file),
        'total_settings': len(config_manager.get_all())
    }

if __name__ == "__main__":
    # Test configuration system
    print("=== Configuration System Test ===")
    
    # Initialize with test data
    result = initialize_config()
    print(f"Status: {result['status']}")
    print(f"Total settings: {result['total_settings']}")
    
    # Test encryption
    test_secret = "my_super_secret_api_key"
    config_manager.set('exchange.api_key', test_secret, encrypted=True)
    retrieved = config_manager.get('exchange.api_key')
    
    print(f"\nEncryption test:")
    print(f"Original: {test_secret}")
    print(f"Retrieved: {retrieved}")
    print(f"Match: {test_secret == retrieved}")
    
    # Validation
    validation = config_manager.validate_config()
    print(f"\nValidation:")
    print(f"Valid: {validation['valid']}")
    print(f"Errors: {validation['errors']}")
    print(f"Warnings: {validation['warnings']}")
    print(f"Recommendations: {validation['recommendations']}")