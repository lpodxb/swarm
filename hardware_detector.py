"""
Advanced Hardware Detection and Resource Management System
==========================================================

This module provides comprehensive hardware detection, profiling, and dynamic
resource allocation for the AI Trading Swarm system.
"""

import psutil
import platform
import cpuinfo
import GPUtil
import torch
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import json
import subprocess
import threading
import time
from datetime import datetime

@dataclass
class HardwareProfile:
    """Hardware profile for system optimization"""
    cpu_cores: int = 0
    cpu_frequency: float = 0.0
    cpu_architecture: str = ""
    ram_total: int = 0  # MB
    ram_available: int = 0  # MB
    gpu_available: bool = False
    gpu_count: int = 0
    gpu_memory: List[int] = field(default_factory=list)  # MB per GPU
    gpu_names: List[str] = field(default_factory=list)
    disk_space: int = 0  # MB
    system_type: str = ""
    python_version: str = ""
    pytorch_version: str = ""
    cuda_available: bool = False
    cuda_version: str = ""
    performance_score: float = 0.0
    optimal_thread_count: int = 0
    optimal_batch_size: int = 0
    memory_per_thread: int = 0

class HardwareDetector:
    """Advanced hardware detection and profiling system"""
    
    def __init__(self):
        self.profile = HardwareProfile()
        self.monitoring_active = False
        self.performance_history = []
        self.resource_usage = {}
        self._lock = threading.Lock()
        
    def detect_system_specs(self) -> HardwareProfile:
        """Comprehensive hardware detection"""
        try:
            # CPU Information
            cpu_info = cpuinfo.get_cpu_info()
            self.profile.cpu_cores = psutil.cpu_count(logical=False)
            self.profile.cpu_frequency = cpu_info.get('hz_advertised_friendly', '0 Hz').split()[0]
            self.profile.cpu_architecture = cpu_info.get('arch_string_raw', platform.machine())
            
            # Memory Information
            memory = psutil.virtual_memory()
            self.profile.ram_total = memory.total // (1024 * 1024)  # Convert to MB
            self.profile.ram_available = memory.available // (1024 * 1024)
            
            # GPU Information
            self._detect_gpu_info()
            
            # Disk Information
            disk = psutil.disk_usage('/')
            self.profile.disk_space = disk.total // (1024 * 1024)  # MB
            
            # System Information
            self.profile.system_type = f"{platform.system()} {platform.release()}"
            self.profile.python_version = platform.python_version()
            self.profile.pytorch_version = torch.__version__
            
            # CUDA Information
            self.profile.cuda_available = torch.cuda.is_available()
            if self.profile.cuda_available:
                self.profile.cuda_version = torch.version.cuda
            
            # Calculate Performance Metrics
            self._calculate_performance_metrics()
            
            return self.profile
            
        except Exception as e:
            print(f"Error detecting hardware specs: {e}")
            return self.profile
    
    def _detect_gpu_info(self):
        """Detect GPU information"""
        try:
            gpus = GPUtil.getGPUs()
            self.profile.gpu_count = len(gpus)
            self.profile.gpu_available = self.profile.gpu_count > 0
            
            if self.profile.gpu_available:
                for gpu in gpus:
                    self.profile.gpu_memory.append(gpu.memoryTotal)  # MB
                    self.profile.gpu_names.append(gpu.name)
        except Exception as e:
            print(f"GPU detection failed: {e}")
            self.profile.gpu_available = False
            self.profile.gpu_count = 0
    
    def _calculate_performance_metrics(self):
        """Calculate system performance score and optimal settings"""
        # CPU Score (0-100)
        cpu_score = min(100, (self.profile.cpu_cores / 16) * 100)
        
        # Memory Score (0-100)
        memory_score = min(100, (self.profile.ram_total / 32768) * 100)
        
        # GPU Score (0-100)
        gpu_score = 0
        if self.profile.gpu_available:
            total_gpu_memory = sum(self.profile.gpu_memory)
            gpu_score = min(100, (total_gpu_memory / 24576) * 100)
        
        # Overall Performance Score
        if self.profile.gpu_available:
            self.profile.performance_score = (cpu_score * 0.3 + memory_score * 0.2 + gpu_score * 0.5)
        else:
            self.profile.performance_score = (cpu_score * 0.6 + memory_score * 0.4)
        
        # Optimal Settings
        self.profile.optimal_thread_count = min(self.profile.cpu_cores, 8)
        
        # Memory allocation per thread
        available_memory = self.profile.ram_available * 0.7  # Use 70% of available memory
        self.profile.memory_per_thread = available_memory // self.profile.optimal_thread_count
        
        # Optimal batch size for AI processing
        if self.profile.gpu_available:
            self.profile.optimal_batch_size = min(64, self.profile.memory_per_thread // 100)
        else:
            self.profile.optimal_batch_size = min(32, self.profile.memory_per_thread // 200)
    
    def get_optimal_config(self) -> Dict[str, Any]:
        """Get optimal configuration based on hardware profile"""
        config = {
            'system': {
                'max_workers': self.profile.optimal_thread_count,
                'batch_size': self.profile.optimal_batch_size,
                'memory_limit_mb': self.profile.memory_per_thread,
                'gpu_enabled': self.profile.gpu_available,
                'cuda_devices': list(range(self.profile.gpu_count)) if self.profile.gpu_available else []
            },
            'trading': {
                'max_concurrent_pairs': min(10, self.profile.optimal_thread_count),
                'ai_model_complexity': self._get_model_complexity(),
                'real_time_analysis': self.profile.performance_score > 70,
                'advanced_features': self.profile.performance_score > 80
            },
            'optimization': {
                'use_gpu_for_backtesting': self.profile.gpu_available,
                'parallel_backtesting': self.profile.cpu_cores >= 4,
                'memory_optimization': self.profile.ram_total < 8192
            }
        }
        return config
    
    def _get_model_complexity(self) -> str:
        """Determine optimal AI model complexity"""
        if self.profile.performance_score >= 90:
            return "high"
        elif self.profile.performance_score >= 70:
            return "medium"
        elif self.profile.performance_score >= 50:
            return "low"
        else:
            return "minimal"
    
    def start_monitoring(self) -> None:
        """Start real-time resource monitoring"""
        self.monitoring_active = True
        monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        monitor_thread.start()
    
    def stop_monitoring(self) -> None:
        """Stop resource monitoring"""
        self.monitoring_active = False
    
    def _monitor_loop(self) -> None:
        """Monitor system resources in background"""
        while self.monitoring_active:
            try:
                with self._lock:
                    # CPU Usage
                    cpu_percent = psutil.cpu_percent(interval=1)
                    
                    # Memory Usage
                    memory = psutil.virtual_memory()
                    
                    # GPU Usage (if available)
                    gpu_usage = []
                    if self.profile.gpu_available:
                        gpus = GPUtil.getGPUs()
                        gpu_usage = [gpu.load * 100 for gpu in gpus]
                    
                    # Store metrics
                    self.resource_usage = {
                        'timestamp': datetime.now(),
                        'cpu_percent': cpu_percent,
                        'memory_percent': memory.percent,
                        'memory_available_mb': memory.available // (1024 * 1024),
                        'gpu_usage': gpu_usage,
                        'temperature': self._get_temperature()
                    }
                    
                    self.performance_history.append(self.resource_usage)
                    
                    # Keep only last 1000 entries
                    if len(self.performance_history) > 1000:
                        self.performance_history = self.performance_history[-1000:]
                
                time.sleep(5)  # Monitor every 5 seconds
                
            except Exception as e:
                print(f"Monitoring error: {e}")
                time.sleep(10)
    
    def _get_temperature(self) -> Optional[float]:
        """Get system temperature (if available)"""
        try:
            temperatures = psutil.sensors_temperatures()
            if temperatures:
                # Try to get CPU temperature
                for name, entries in temperatures.items():
                    if 'cpu' in name.lower() and entries:
                        return entries[0].current
            return None
        except:
            return None
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Get comprehensive performance report"""
        if not self.performance_history:
            return {'status': 'no_data'}
        
        cpu_usage = [p['cpu_percent'] for p in self.performance_history]
        memory_usage = [p['memory_percent'] for p in self.performance_history]
        
        report = {
            'system_status': 'healthy' if np.mean(cpu_usage) < 80 else 'stressed',
            'avg_cpu_usage': np.mean(cpu_usage),
            'max_cpu_usage': np.max(cpu_usage),
            'avg_memory_usage': np.mean(memory_usage),
            'max_memory_usage': np.max(memory_usage),
            'monitoring_duration_minutes': len(self.performance_history) * 5 // 60,
            'recommendations': self._get_performance_recommendations(cpu_usage, memory_usage)
        }
        
        return report
    
    def _get_performance_recommendations(self, cpu_usage: List[float], 
                                       memory_usage: List[float]) -> List[str]:
        """Get performance optimization recommendations"""
        recommendations = []
        
        avg_cpu = np.mean(cpu_usage)
        avg_memory = np.mean(memory_usage)
        
        if avg_cpu > 80:
            recommendations.append("Consider reducing thread count or batch size")
        
        if avg_memory > 85:
            recommendations.append("Enable memory optimization features")
        
        if self.profile.gpu_available and avg_cpu < 50:
            recommendations.append("Offload more computations to GPU")
        
        if not recommendations:
            recommendations.append("System performance is optimal")
        
        return recommendations
    
    def save_profile(self, filepath: str) -> None:
        """Save hardware profile to file"""
        profile_data = {
            'hardware': self.profile.__dict__,
            'timestamp': datetime.now().isoformat(),
            'optimal_config': self.get_optimal_config()
        }
        
        with open(filepath, 'w') as f:
            json.dump(profile_data, f, indent=2, default=str)
    
    def load_profile(self, filepath: str) -> HardwareProfile:
        """Load hardware profile from file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        profile_dict = data['hardware']
        self.profile = HardwareProfile(**profile_dict)
        return self.profile

# Global hardware detector instance
hardware_detector = HardwareDetector()

def get_system_info() -> Dict[str, Any]:
    """Quick system information retrieval"""
    detector = HardwareDetector()
    profile = detector.detect_system_specs()
    
    return {
        'cpu': f"{profile.cpu_cores} cores @ {profile.cpu_frequency} GHz",
        'memory': f"{profile.ram_total} MB total, {profile.ram_available} MB available",
        'gpu': f"{profile.gpu_count} GPU(s)" if profile.gpu_available else "No GPU",
        'performance_score': round(profile.performance_score, 1),
        'cuda_available': profile.cuda_available,
        'optimal_threads': profile.optimal_thread_count,
        'optimal_batch_size': profile.optimal_batch_size
    }

if __name__ == "__main__":
    # Test hardware detection
    print("=== Hardware Detection Test ===")
    detector = HardwareDetector()
    profile = detector.detect_system_specs()
    
    print(f"CPU Cores: {profile.cpu_cores}")
    print(f"CPU Frequency: {profile.cpu_frequency} GHz")
    print(f"Total RAM: {profile.ram_total} MB")
    print(f"GPU Available: {profile.gpu_available}")
    print(f"Performance Score: {profile.performance_score}")
    print(f"Optimal Threads: {profile.optimal_thread_count}")
    print(f"Optimal Batch Size: {profile.optimal_batch_size}")
    
    print("\n=== Optimal Configuration ===")
    config = detector.get_optimal_config()
    print(json.dumps(config, indent=2))