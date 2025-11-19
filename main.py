#!/usr/bin/env python3
"""
AI Trading Swarm - Enhanced Edition
===================================

Main entry point for the enhanced AI Trading Swarm system.
This application provides a complete GUI interface with hardware detection,
configuration management, and advanced trading capabilities.
"""

import sys
import os
import asyncio
import argparse
from pathlib import Path
import logging
import platform
from typing import Dict, Any
from datetime import datetime

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import our modules
from main_gui import main as gui_main
from hardware_detector import HardwareDetector, get_system_info
from config_manager import SecureConfigManager, initialize_config
from enhanced_agents import initialize_agents
from telegram_bot import initialize_telegram_bot

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ai_trading_swarm.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("AI_Trading_Swarm")

class TradingSwarmSystem:
    """Main AI Trading Swarm system class"""
    
    def __init__(self):
        self.hardware_detector = HardwareDetector()
        self.config_manager = SecureConfigManager()
        self.agents = None
        self.is_initialized = False
        self.start_time = datetime.now()
        
    async def initialize(self, mode: str = "paper"):
        """Initialize the trading system"""
        try:
            logger.info("Initializing AI Trading Swarm Enhanced Edition...")
            
            # 1. Hardware Detection
            logger.info("Detecting system hardware...")
            hardware_profile = self.hardware_detector.detect_system_specs()
            system_info = get_system_info()
            
            logger.info(f"CPU: {system_info['cpu']}")
            logger.info(f"Memory: {system_info['memory']}")
            logger.info(f"GPU: {system_info['gpu']}")
            logger.info(f"Performance Score: {system_info['performance_score']}")
            
            # 2. Configuration Management
            logger.info("Setting up configuration...")
            config_result = initialize_config(hardware_profile)
            
            if not config_result['validation_report']['valid']:
                logger.warning("Configuration validation issues detected")
                for warning in config_result['validation_report']['warnings']:
                    logger.warning(f"Config Warning: {warning}")
            
            # 3. AI Agent Initialization
            logger.info("Initializing AI agents...")
            self.agents = initialize_agents()
            
            # 4. Telegram Bot Initialization (if configured)
            if self.config_manager.get('telegram.enabled', False):
                logger.info("Initializing Telegram bot...")
                await initialize_telegram_bot()
            
            # 5. Set trading mode
            self.config_manager.set('trading_mode', mode)
            
            self.is_initialized = True
            logger.info("✓ AI Trading Swarm initialized successfully!")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize system: {e}")
            return False
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status"""
        if not self.is_initialized:
            return {'status': 'not_initialized'}
        
        uptime = datetime.now() - self.start_time
        
        return {
            'status': 'running',
            'uptime_seconds': uptime.total_seconds(),
            'hardware_profile': {
                'cpu_cores': self.hardware_detector.profile.cpu_cores,
                'ram_total_mb': self.hardware_detector.profile.ram_total,
                'gpu_available': self.hardware_detector.profile.gpu_available,
                'performance_score': self.hardware_detector.profile.performance_score
            },
            'configuration': {
                'trading_mode': self.config_manager.get('trading_mode', 'unknown'),
                'total_settings': len(self.config_manager.get_all())
            },
            'agents': {
                'initialized': self.agents is not None,
                'count': len(self.agents) if self.agents else 0
            }
        }
    
    async def shutdown(self):
        """Shutdown the system gracefully"""
        logger.info("Shutting down AI Trading Swarm...")
        
        try:
            # Stop Telegram bot
            from telegram_bot import stop_telegram_bot
            await stop_telegram_bot()
            
            # Stop hardware monitoring
            self.hardware_detector.stop_monitoring()
            
            logger.info("✓ System shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

def print_banner():
    """Print application banner"""
    banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║    🤖 AI TRADING SWARM - ENHANCED EDITION 🤖                                ║
║                                                                              ║
║    Advanced AI-Powered Cryptocurrency Trading System                        ║
║    with Hardware-Aware Optimization & Multi-Agent Intelligence              ║
║                                                                              ║
║    Version: 1.0.0                                                           ║
║    Platform: {}                                                             ║
║    Python: {}                                                               ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """.format(platform.system(), f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    
    print(banner)

def setup_environment():
    """Setup application environment"""
    
    # Create necessary directories
    directories = ['config', 'data', 'logs', 'resources', 'backups']
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    
    # Set up logging
    logs_dir = Path('logs')
    logs_dir.mkdir(exist_ok=True)
    
    # Create default configuration if it doesn't exist
    config_file = Path('config/config.json')
    if not config_file.exists():
        logger.info("Creating default configuration...")
        config_manager.create_default_config()

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='AI Trading Swarm - Enhanced Edition',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Start in GUI mode
  %(prog)s --mode paper             # Start in paper trading mode
  %(prog)s --mode live              # Start in live trading mode (USE WITH CAUTION!)
  %(prog)s --config wizard          # Run configuration wizard only
  %(prog)s --no-gui                 # Start without GUI (for servers)
  %(prog)s --version                # Show version information
        """
    )
    
    parser.add_argument(
        '--mode', '-m',
        choices=['paper', 'live', 'backtest'],
        default='paper',
        help='Trading mode (default: paper)'
    )
    
    parser.add_argument(
        '--config', '-c',
        choices=['wizard', 'validate', 'import', 'export'],
        help='Configuration management mode'
    )
    
    parser.add_argument(
        '--no-gui',
        action='store_true',
        help='Run without GUI (server mode)'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='AI Trading Swarm Enhanced Edition v1.0.0'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging'
    )
    
    parser.add_argument(
        '--hardware-check',
        action='store_true',
        help='Perform hardware compatibility check only'
    )
    
    return parser.parse_args()

async def hardware_check_mode():
    """Run hardware compatibility check"""
    print("🔍 Hardware Compatibility Check")
    print("=" * 50)
    
    detector = HardwareDetector()
    profile = detector.detect_system_specs()
    system_info = get_system_info()
    
    print(f"CPU: {system_info['cpu']}")
    print(f"Memory: {system_info['memory']}")
    print(f"GPU: {system_info['gpu']}")
    print(f"CUDA Available: {system_info['cuda_available']}")
    print(f"Performance Score: {system_info['performance_score']}/100")
    print(f"Optimal Threads: {system_info['optimal_threads']}")
    print(f"Optimal Batch Size: {system_info['optimal_batch_size']}")
    
    print("\n📊 System Requirements Analysis:")
    
    # Check minimum requirements
    min_score = 50
    min_ram = 4096  # 4GB
    min_cores = 4
    
    compatibility_score = 0
    total_checks = 4
    
    # Performance score check
    if system_info['performance_score'] >= min_score:
        print(f"✅ Performance Score: {system_info['performance_score']} (Meets requirements)")
        compatibility_score += 1
    else:
        print(f"❌ Performance Score: {system_info['performance_score']} (Below minimum {min_score})")
    
    # RAM check
    ram_mb = profile.ram_total
    if ram_mb >= min_ram:
        print(f"✅ Memory: {ram_mb} MB (Meets requirements)")
        compatibility_score += 1
    else:
        print(f"❌ Memory: {ram_mb} MB (Below minimum {min_ram} MB)")
    
    # CPU cores check
    if profile.cpu_cores >= min_cores:
        print(f"✅ CPU Cores: {profile.cpu_cores} (Meets requirements)")
        compatibility_score += 1
    else:
        print(f"❌ CPU Cores: {profile.cpu_cores} (Below minimum {min_cores})")
    
    # GPU check
    if profile.gpu_available:
        print(f"✅ GPU: Available ({profile.gpu_count} GPU(s))")
        compatibility_score += 1
    else:
        print(f"⚠️  GPU: Not available (CPU-only mode will be used)")
        compatibility_score += 0.5  # Partial credit
    
    # Overall compatibility
    compatibility_percentage = (compatibility_score / total_checks) * 100
    
    print(f"\n🎯 Overall Compatibility: {compatibility_percentage:.1f}%")
    
    if compatibility_percentage >= 75:
        print("✅ System is FULLY COMPATIBLE with AI Trading Swarm!")
        print("   All features will be available.")
    elif compatibility_percentage >= 50:
        print("⚠️  System is PARTIALLY COMPATIBLE.")
        print("   Basic features will work, but some advanced features may be limited.")
    else:
        print("❌ System is NOT COMPATIBLE.")
        print("   Consider upgrading hardware or using a different system.")
    
    print(f"\n💡 Recommendations:")
    if system_info['performance_score'] < min_score:
        print("   • Consider upgrading CPU for better performance")
    if ram_mb < min_ram:
        print("   • Add more RAM (minimum 4GB, recommended 8GB)")
    if not profile.gpu_available:
        print("   • Add GPU with CUDA support for enhanced AI performance")
    
    return compatibility_percentage >= 50

async def config_mode(action: str):
    """Run configuration management mode"""
    config_manager = SecureConfigManager()
    
    if action == 'wizard':
        print("🔧 Configuration Wizard")
        print("=" * 30)
        
        # This would normally show the GUI wizard
        # For CLI mode, we'll do basic setup
        print("Configuration wizard would open here in GUI mode.")
        print("Use --no-gui flag to run in CLI mode for server environments.")
        
    elif action == 'validate':
        print("🔍 Configuration Validation")
        print("=" * 30)
        
        report = config_manager.validate_config()
        
        print(f"Valid: {report['valid']}")
        print(f"Errors: {len(report['errors'])}")
        print(f"Warnings: {len(report['warnings'])}")
        print(f"Missing Fields: {len(report['missing_fields'])}")
        print(f"Recommendations: {len(report['recommendations'])}")
        
        if report['errors']:
            print("\nErrors:")
            for error in report['errors']:
                print(f"  ❌ {error}")
        
        if report['warnings']:
            print("\nWarnings:")
            for warning in report['warnings']:
                print(f"  ⚠️  {warning}")
        
        if report['missing_fields']:
            print("\nMissing Fields:")
            for field in report['missing_fields']:
                print(f"  🔍 {field}")
        
        if report['recommendations']:
            print("\nRecommendations:")
            for rec in report['recommendations']:
                print(f"  💡 {rec}")
        
        return report['valid']
    
    elif action == 'export':
        print("💾 Exporting Configuration")
        print("=" * 30)
        
        export_file = f"config_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        config_manager.export_config(export_file, include_secrets=False)
        print(f"Configuration exported to: {export_file}")
        
    elif action == 'import':
        print("📥 Importing Configuration")
        print("=" * 30)
        
        # In a real implementation, you'd specify the file
        print("Please specify the configuration file to import.")
        print("Usage: --config import --config-file <path>")
    
    return True

async def main():
    """Main application entry point"""
    
    # Print banner
    print_banner()
    
    # Parse arguments
    args = parse_arguments()
    
    # Setup environment
    setup_environment()
    
    # Configure logging level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Handle different modes
    if args.hardware_check:
        success = await hardware_check_mode()
        return 0 if success else 1
    
    if args.config:
        success = await config_mode(args.config)
        return 0 if success else 1
    
    # Initialize main system
    system = TradingSwarmSystem()
    
    try:
        # Initialize system
        init_success = await system.initialize(args.mode)
        
        if not init_success:
            print("❌ Failed to initialize AI Trading Swarm")
            return 1
        
        # Print system status
        status = system.get_system_status()
        print(f"\n✅ System Status: {status['status'].upper()}")
        print(f"🕐 Uptime: {status['uptime_seconds']:.1f} seconds")
        print(f"🤖 AI Agents: {status['agents']['count']} active")
        print(f"⚙️  Configuration: {status['configuration']['total_settings']} settings")
        
        # Start GUI or server mode
        if args.no_gui:
            print("\n🖥️  Starting in server mode (no GUI)...")
            print("Press Ctrl+C to stop the server.")
            
            try:
                while True:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                print("\n🛑 Shutting down server...")
                
        else:
            print("\n🖥️  Starting GUI application...")
            
            # Start GUI
            gui_success = gui_main()
            
            if not gui_success:
                print("❌ GUI application failed to start")
                return 1
        
        return 0
        
    except KeyboardInterrupt:
        print("\n🛑 Received interrupt signal, shutting down...")
        await system.shutdown()
        return 0
        
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        print(f"\n❌ Unexpected error: {e}")
        await system.shutdown()
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n🛑 Application interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n💥 Fatal error: {e}")
        sys.exit(1)