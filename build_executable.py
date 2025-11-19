"""
Executable Builder for AI Trading Swarm
=======================================

Cross-platform executable builder with hardware detection,
automatic dependency management, and installer creation.
"""

import sys
import os
import platform
import subprocess
import shutil
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
import argparse
import tempfile
import zipfile
import tarfile
from datetime import datetime

class ExecutableBuilder:
    """Advanced executable builder for AI Trading Swarm"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.build_dir = self.project_root / "build"
        self.dist_dir = self.project_root / "dist"
        self.specs_dir = self.project_root / "specs"
        
        # Platform-specific settings
        self.platform = platform.system().lower()
        self.architecture = platform.machine()
        self.python_version = platform.python_version()
        
        # Dependencies
        self.required_packages = [
            'PySide6>=6.5.0',
            'torch>=2.0.0',
            'numpy>=1.24.0',
            'pandas>=2.0.0',
            'ccxt>=4.2.0',
            'python-telegram-bot>=20.0',
            'cryptography>=3.4.0',
            'psutil>=5.9.0',
            'GPUtil>=1.4.0',
            'cpuinfo>=9.0.0',
            'asyncpg>=0.28.0',
            'redis>=4.6.0',
            'sqlalchemy>=2.0.0',
            'plotly>=5.15.0',
            'scikit-learn>=1.3.0',
            'scipy>=1.10.0',
            'matplotlib>=3.7.0',
            'requests>=2.28.0',
            'websockets>=11.0.0',
            'python-dotenv>=1.0.0',
            'pydantic>=2.0.0',
            'pyyaml>=6.0.0',
            'schedule>=1.2.0',
            'ollama>=0.1.0',
            'openai>=1.0.0',
            'transformers>=4.30.0'
        ]
        
        # Hidden imports for PyInstaller
        self.hidden_imports = [
            'PySide6.QtCore',
            'PySide6.QtGui',
            'PySide6.QtWidgets',
            'PySide6.QtNetwork',
            'PySide6.QtOpenGL',
            'torch',
            'torchvision',
            'torchaudio',
            'sklearn',
            'sklearn.metrics',
            'sklearn.preprocessing',
            'sklearn.model_selection',
            'sklearn.ensemble',
            'sklearn.linear_model',
            'sklearn.svm',
            'sklearn.cluster',
            'sklearn.decomposition',
            'sklearn.neural_network',
            'sklearn.tree',
            'sklearn.naive_bayes',
            'sklearn.neighbors',
            'sklearn.feature_selection',
            'sklearn.pipeline',
            'sklearn.base',
            'sklearn.utils',
            'sklearn.exceptions',
            'sklearn.datasets',
            'sklearn.manifold',
            'sklearn.discriminant_analysis',
            'sklearn.cross_decomposition',
            'sklearn.covariance',
            'sklearn.mixture',
            'sklearn.random_projection',
            'sklearn.kernel_approximation',
            'sklearn.compose',
            'sklearn.impute',
            'sklearn.preprocessing',
            'sklearn.feature_extraction',
            'sklearn.feature_selection',
            'sklearn.model_selection',
            'sklearn.metrics',
            'sklearn.utils',
            'sklearn.base',
            'sklearn.exceptions',
            'sklearn.multiclass',
            'sklearn.multioutput',
            'sklearn.semi_supervised',
            'sklearn.experimental',
            'sklearn.inspection',
            'sklearn.compose',
            'sklearn.pipeline',
            'sklearn.impute',
            'sklearn.preprocessing',
            'sklearn.feature_extraction',
            'sklearn.feature_selection',
            'sklearn.model_selection',
            'sklearn.metrics',
            'sklearn.utils',
            'sklearn.base',
            'sklearn.exceptions',
            'sklearn.multiclass',
            'sklearn.multioutput',
            'sklearn.semi_supervised',
            'sklearn.experimental',
            'sklearn.inspection',
            'sklearn.compose',
            'sklearn.pipeline',
            'sklearn.impute',
            'sklearn.preprocessing',
            'sklearn.feature_extraction',
            'sklearn.feature_selection',
            'sklearn.model_selection',
            'sklearn.metrics',
            'sklearn.utils',
            'sklearn.base',
            'sklearn.exceptions',
            'sklearn.multiclass',
            'sklearn.multioutput',
            'sklearn.semi_supervised',
            'sklearn.experimental',
            'sklearn.inspection'
        ]
        
        # Data files to include
        self.data_files = [
            ('config', 'config'),
            ('data', 'data'),
            ('logs', 'logs'),
            ('resources', 'resources'),
            ('README.md', 'README.md'),
            ('LICENSE', 'LICENSE')
        ]
        
    def check_dependencies(self) -> Dict[str, Any]:
        """Check and validate dependencies"""
        results = {
            'missing_packages': [],
            'version_conflicts': [],
            'warnings': [],
            'can_build': True
        }
        
        try:
            import pkg_resources
            
            for package_spec in self.required_packages:
                package_name = package_spec.split('>=')[0].split('==')[0]
                
                try:
                    pkg_resources.get_distribution(package_name)
                except pkg_resources.DistributionNotFound:
                    results['missing_packages'].append(package_spec)
                except pkg_resources.VersionConflict as e:
                    results['version_conflicts'].append(str(e))
                    
        except ImportError:
            # Fallback to simple import checks
            for package_spec in self.required_packages:
                package_name = package_spec.split('>=')[0].split('==')[0]
                
                try:
                    __import__(package_name.replace('-', '_'))
                except ImportError:
                    results['missing_packages'].append(package_spec)
        
        # Check for critical dependencies
        critical_packages = ['PySide6', 'torch', 'numpy', 'pandas']
        missing_critical = [pkg for pkg in results['missing_packages'] 
                           if any(crit in pkg for crit in critical_packages)]
        
        if missing_critical:
            results['can_build'] = False
            results['warnings'].append(f"Missing critical packages: {', '.join(missing_critical)}")
        
        return results
    
    def install_dependencies(self) -> bool:
        """Install missing dependencies"""
        dep_check = self.check_dependencies()
        
        if not dep_check['missing_packages']:
            print("All dependencies are already installed.")
            return True
        
        print(f"Installing {len(dep_check['missing_packages'])} missing packages...")
        
        for package in dep_check['missing_packages']:
            try:
                subprocess.run([sys.executable, '-m', 'pip', 'install', package], 
                             check=True, capture_output=True)
                print(f"✓ Installed {package}")
            except subprocess.CalledProcessError as e:
                print(f"✗ Failed to install {package}: {e}")
                return False
        
        return True
    
    def create_build_spec(self, output_name: str = "AI_Trading_Swarm") -> str:
        """Create PyInstaller spec file"""
        
        spec_content = f"""
# -*- mode: python ; coding: utf-8 -*-

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Get the current directory
current_dir = os.path.dirname(os.path.abspath(__file__))

block_cipher = None

# Collect all necessary data files
datas = []

# Add PySide6 data files
datas += collect_data_files('PySide6')

# Add torch data files
datas += collect_data_files('torch')
datas += collect_data_files('torchvision')
datas += collect_data_files('torchaudio')

# Add sklearn data files
datas += collect_data_files('sklearn')

# Add config and data directories
if os.path.exists('config'):
    datas.append(('config', 'config'))
if os.path.exists('data'):
    datas.append(('data', 'data'))
if os.path.exists('resources'):
    datas.append(('resources', 'resources'))

# Add hidden imports
hiddenimports = {self.hidden_imports}

# Platform-specific binaries
binaries = []

if sys.platform == 'win32':
    # Windows-specific binaries
    binaries += [
        ('C:/Windows/System32/opengl32.dll', ''),
        ('C:/Windows/System32/glu32.dll', ''),
    ]
elif sys.platform == 'darwin':
    # macOS-specific binaries
    pass
else:
    # Linux-specific binaries
    pass

a = Analysis(
    ['main_gui.py'],
    pathex=[current_dir],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='{output_name}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='resources/icon.ico' if os.path.exists('resources/icon.ico') else None,
)

# Create app bundle for macOS
if sys.platform == 'darwin':
    app = BUNDLE(
        exe,
        name='{output_name}.app',
        icon='resources/icon.icns' if os.path.exists('resources/icon.icns') else None,
        bundle_identifier='com.enhancedtrading.ai-trading-swarm',
        version='1.0.0',
        info_plist={{
            'CFBundleDisplayName': 'AI Trading Swarm',
            'CFBundleShortVersionString': '1.0.0',
            'CFBundleVersion': '1.0.0',
            'NSHighResolutionCapable': True,
            'NSRequiresAquaSystemAppearance': False,
        }},
    )
"""
        
        spec_file = self.specs_dir / f"{output_name}.spec"
        self.specs_dir.mkdir(exist_ok=True)
        
        with open(spec_file, 'w') as f:
            f.write(spec_content)
        
        return str(spec_file)
    
    def build_executable(self, output_name: str = "AI_Trading_Swarm", 
                        clean: bool = True) -> bool:
        """Build the executable using PyInstaller"""
        
        print(f"Building executable for {self.platform} ({self.architecture})...")
        
        # Clean previous builds
        if clean and self.build_dir.exists():
            shutil.rmtree(self.build_dir)
        if clean and self.dist_dir.exists():
            shutil.rmtree(self.dist_dir)
        
        # Create build directories
        self.build_dir.mkdir(exist_ok=True)
        self.dist_dir.mkdir(exist_ok=True)
        
        # Create spec file
        spec_file = self.create_build_spec(output_name)
        
        # Build command
        cmd = [
            sys.executable, '-m', 'PyInstaller',
            '--clean',
            '--noconfirm',
            spec_file
        ]
        
        try:
            print("Running PyInstaller...")
            result = subprocess.run(cmd, check=True, capture_output=False, text=True)
            
            if result.returncode == 0:
                print("✓ Executable built successfully!")
                return True
            else:
                print(f"✗ Build failed with return code: {result.returncode}")
                return False
                
        except subprocess.CalledProcessError as e:
            print(f"✗ Build failed: {e}")
            return False
    
    def create_installer(self, executable_path: str, output_name: str) -> bool:
        """Create platform-specific installer"""
        
        if self.platform == 'windows':
            return self._create_windows_installer(executable_path, output_name)
        elif self.platform == 'darwin':
            return self._create_macos_installer(executable_path, output_name)
        else:
            return self._create_linux_installer(executable_path, output_name)
    
    def _create_windows_installer(self, executable_path: str, output_name: str) -> bool:
        """Create Windows installer using NSIS"""
        
        # Create NSIS script
        nsis_script = f"""
!define APP_NAME "AI Trading Swarm"
!define COMP_NAME "Enhanced Trading Systems"
!define VERSION "1.0.0"
!define COPYRIGHT "© 2024 Enhanced Trading Systems"
!define DESCRIPTION "Advanced AI-powered cryptocurrency trading system"
!define INSTALLER_NAME "{output_name}_Setup.exe"
!define MAIN_APP_EXE "{output_name}.exe"
!define INSTALL_TYPE "SetShellVarContext current"
!define REG_ROOT "HKCU"
!define REG_APP_PATH "Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\${{MAIN_APP_EXE}}"
!define UNINSTALL_PATH "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\${{APP_NAME}}"

Var StartMenuGroup

!include "MUI2.nsh"

!define MUI_ABORTWARNING
!define MUI_ICON "resources\\icon.ico"
!define MUI_UNICON "resources\\icon.ico"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_STARTMENU Application $StartMenuGroup
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Name "${{APP_NAME}}"
OutFile "{self.dist_dir / f'{output_name}_Setup.exe'}"
InstallDir "$PROGRAMFILES64\\${{APP_NAME}}"
InstallDirRegKey "${{REG_ROOT}}" "${{REG_APP_PATH}}" ""
RequestExecutionLevel admin

Section "MainSection" SEC01
    SetOutPath "$INSTDIR"
    SetOverwrite ifnewer
    
    ; Main executable
    File "{executable_path}"
    
    ; Data directories
    SetOutPath "$INSTDIR\\config"
    File /r "config\\*.*"
    
    SetOutPath "$INSTDIR\\resources"
    File /r "resources\\*.*"
    
    ; Create uninstaller
    WriteUninstaller "$INSTDIR\\uninstall.exe"
    
    ; Registry entries
    WriteRegStr "${{REG_ROOT}}" "${{REG_APP_PATH}}" "" "$INSTDIR\\${{MAIN_APP_EXE}}"
    WriteRegStr "${{REG_ROOT}}" "${{UNINSTALL_PATH}}" "DisplayName" "${{APP_NAME}}"
    WriteRegStr "${{REG_ROOT}}" "${{UNINSTALL_PATH}}" "UninstallString" "$INSTDIR\\uninstall.exe"
    WriteRegStr "${{REG_ROOT}}" "${{UNINSTALL_PATH}}" "DisplayIcon" "$INSTDIR\\${{MAIN_APP_EXE}}"
    WriteRegStr "${{REG_ROOT}}" "${{UNINSTALL_PATH}}" "DisplayVersion" "${{VERSION}}"
    WriteRegStr "${{REG_ROOT}}" "${{UNINSTALL_PATH}}" "Publisher" "${{COMP_NAME}}"
    
    ; Start menu shortcuts
    !insertmacro MUI_STARTMENU_WRITE_BEGIN Application
        CreateDirectory "$SMPROGRAMS\\$StartMenuGroup"
        CreateShortCut "$SMPROGRAMS\\$StartMenuGroup\\${{APP_NAME}}.lnk" "$INSTDIR\\${{MAIN_APP_EXE}}"
        CreateShortCut "$SMPROGRAMS\\$StartMenuGroup\\Uninstall.lnk" "$INSTDIR\\uninstall.exe"
    !insertmacro MUI_STARTMENU_WRITE_END
SectionEnd

Section Uninstall
    Delete "$INSTDIR\\*.*"
    RMDir "$INSTDIR"
    
    DeleteRegKey "${{REG_ROOT}}" "${{REG_APP_PATH}}"
    DeleteRegKey "${{REG_ROOT}}" "${{UNINSTALL_PATH}}"
    
    !insertmacro MUI_STARTMENU_GETFOLDER Application $StartMenuGroup
    Delete "$SMPROGRAMS\\$StartMenuGroup\\*.*"
    RMDir "$SMPROGRAMS\\$StartMenuGroup"
SectionEnd
"""
        
        # Write NSIS script
        nsis_file = self.dist_dir / f"{output_name}_installer.nsi"
        with open(nsis_file, 'w') as f:
            f.write(nsis_script)
        
        # Try to build with NSIS
        try:
            # Try common NSIS locations
            nsis_paths = [
                "C:/Program Files (x86)/NSIS/makensis.exe",
                "C:/Program Files/NSIS/makensis.exe",
                "makensis"
            ]
            
            nsis_exe = None
            for path in nsis_paths:
                if os.path.exists(path):
                    nsis_exe = path
                    break
            
            if nsis_exe:
                subprocess.run([nsis_exe, str(nsis_file)], check=True)
                print("✓ Windows installer created successfully!")
                return True
            else:
                print("⚠ NSIS not found. Skipping Windows installer creation.")
                return False
                
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to create Windows installer: {e}")
            return False
    
    def _create_macos_installer(self, executable_path: str, output_name: str) -> bool:
        """Create macOS installer (DMG)"""
        
        try:
            # Create app bundle structure
            app_bundle = self.dist_dir / f"{output_name}.app"
            contents_dir = app_bundle / "Contents"
            macos_dir = contents_dir / "MacOS"
            resources_dir = contents_dir / "Resources"
            
            # Create directories
            macos_dir.mkdir(parents=True, exist_ok=True)
            resources_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy executable
            shutil.copy2(executable_path, macos_dir / output_name)
            os.chmod(macos_dir / output_name, 0o755)
            
            # Create Info.plist
            info_plist = contents_dir / "Info.plist"
            plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>{output_name}</string>
    <key>CFBundleIdentifier</key>
    <string>com.enhancedtrading.ai-trading-swarm</string>
    <key>CFBundleName</key>
    <string>AI Trading Swarm</string>
    <key>CFBundleDisplayName</key>
    <string>AI Trading Swarm</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0.0</string>
    <key>CFBundleVersion</key>
    <string>1.0.0</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.14</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>NSRequiresAquaSystemAppearance</key>
    <false/>
    <key>NSAppTransportSecurity</key>
    <dict>
        <key>NSAllowsArbitraryLoads</key>
        <true/>
    </dict>
</dict>
</plist>"""
            
            with open(info_plist, 'w') as f:
                f.write(plist_content)
            
            print("✓ macOS app bundle created successfully!")
            return True
            
        except Exception as e:
            print(f"✗ Failed to create macOS installer: {e}")
            return False
    
    def _create_linux_installer(self, executable_path: str, output_name: str) -> bool:
        """Create Linux installer (AppImage or tar.gz)"""
        
        try:
            # Create AppDir structure for AppImage
            app_dir = self.dist_dir / f"{output_name}.AppDir"
            app_dir.mkdir(exist_ok=True)
            
            # Copy executable
            shutil.copy2(executable_path, app_dir / output_name)
            os.chmod(app_dir / output_name, 0o755)
            
            # Create desktop file
            desktop_file = app_dir / f"{output_name}.desktop"
            desktop_content = f"""[Desktop Entry]
Type=Application
Name=AI Trading Swarm
Comment=Advanced AI-powered cryptocurrency trading system
Exec={output_name}
Icon=ai-trading-swarm
Categories=Office;Finance;
"""
            
            with open(desktop_file, 'w') as f:
                f.write(desktop_content)
            
            # Create AppRun script
            apprun_file = app_dir / "AppRun"
            apprun_content = f"""#!/bin/bash
SELF=$(readlink -f "$0")
HERE=${{SELF%/*}}
export PATH="${{HERE}}:${{PATH}}"
export LD_LIBRARY_PATH="${{HERE}}/lib:${{LD_LIBRARY_PATH}}"
exec "${{HERE}}/{output_name}" "$@"
"""
            
            with open(apprun_file, 'w') as f:
                f.write(apprun_content)
            
            os.chmod(apprun_file, 0o755)
            
            print("✓ Linux AppDir created successfully!")
            
            # Create tar.gz archive as fallback
            with tarfile.open(self.dist_dir / f"{output_name}_linux.tar.gz", "w:gz") as tar:
                tar.add(app_dir, arcname=output_name)
            
            return True
            
        except Exception as e:
            print(f"✗ Failed to create Linux installer: {e}")
            return False
    
    def create_portable_version(self, executable_path: str, output_name: str) -> bool:
        """Create portable version with all dependencies"""
        
        try:
            portable_dir = self.dist_dir / f"{output_name}_Portable"
            portable_dir.mkdir(exist_ok=True)
            
            # Copy executable
            shutil.copy2(executable_path, portable_dir / f"{output_name}{'.exe' if self.platform == 'windows' else ''}")
            
            # Copy data directories
            for src, dst in self.data_files:
                src_path = self.project_root / src
                if src_path.exists():
                    dst_path = portable_dir / dst
                    if src_path.is_dir():
                        shutil.copytree(src_path, dst_path, dirs_exist_ok=True)
                    else:
                        shutil.copy2(src_path, dst_path)
            
            # Create README for portable version
            readme_content = f"""
AI Trading Swarm - Portable Version
===================================

This is the portable version of AI Trading Swarm.

To run the application:
1. Double-click {output_name}{'.exe' if self.platform == 'windows' else ''}
2. Follow the setup wizard
3. Configure your trading preferences

System Requirements:
- {self.platform.title()} {self.architecture}
- Python 3.8+ (included in executable)
- 4GB RAM minimum, 8GB recommended
- GPU with CUDA support (optional, for enhanced performance)

Configuration:
- Config files are stored in the config/ directory
- Data files are stored in the data/ directory
- Logs are written to the logs/ directory

For support, visit: https://github.com/enhancedtrading/ai-trading-swarm
"""
            
            with open(portable_dir / "README_Portable.txt", 'w') as f:
                f.write(readme_content)
            
            # Create run script
            if self.platform != 'windows':
                run_script = portable_dir / "run.sh"
                run_content = f"#!/bin/bash\ncd \"$(dirname \"$0\")\"\n./{output_name}\n"
                
                with open(run_script, 'w') as f:
                    f.write(run_content)
                
                os.chmod(run_script, 0o755)
            
            print("✓ Portable version created successfully!")
            return True
            
        except Exception as e:
            print(f"✗ Failed to create portable version: {e}")
            return False
    
    def generate_build_report(self, build_success: bool, duration: float) -> Dict[str, Any]:
        """Generate comprehensive build report"""
        
        report = {
            'build_info': {
                'timestamp': datetime.now().isoformat(),
                'platform': self.platform,
                'architecture': self.architecture,
                'python_version': self.python_version,
                'duration_seconds': duration,
                'success': build_success
            },
            'dependencies': self.check_dependencies(),
            'output_files': [],
            'size_info': {},
            'system_requirements': {
                'minimum_ram_gb': 4,
                'recommended_ram_gb': 8,
                'minimum_disk_space_gb': 2,
                'gpu_required': False,
                'cuda_recommended': True
            }
        }
        
        # List output files
        if self.dist_dir.exists():
            for file_path in self.dist_dir.rglob('*'):
                if file_path.is_file():
                    relative_path = file_path.relative_to(self.dist_dir)
                    report['output_files'].append(str(relative_path))
                    report['size_info'][str(relative_path)] = file_path.stat().st_size
        
        return report
    
    def save_build_report(self, report: Dict[str, Any]):
        """Save build report to file"""
        report_file = self.dist_dir / "build_report.json"
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Also create human-readable report
        report_text = f"""
AI Trading Swarm - Build Report
===============================

Build Information:
- Timestamp: {report['build_info']['timestamp']}
- Platform: {report['build_info']['platform']} ({report['build_info']['architecture']})
- Python Version: {report['build_info']['python_version']}
- Build Duration: {report['build_info']['duration_seconds']:.2f} seconds
- Success: {'Yes' if report['build_info']['success'] else 'No'}

Dependencies:
- Missing Packages: {len(report['dependencies']['missing_packages'])}
- Version Conflicts: {len(report['dependencies']['version_conflicts'])}
- Warnings: {len(report['dependencies']['warnings'])}

System Requirements:
- Minimum RAM: {report['system_requirements']['minimum_ram_gb']} GB
- Recommended RAM: {report['system_requirements']['recommended_ram_gb']} GB
- Disk Space: {report['system_requirements']['minimum_disk_space_gb']} GB
- GPU Required: {'Yes' if report['system_requirements']['gpu_required'] else 'No'}
- CUDA Recommended: {'Yes' if report['system_requirements']['cuda_recommended'] else 'No'}

Output Files:
{chr(10).join(f'- {file}' for file in report['output_files'])}

Size Information:
{chr(10).join(f'- {file}: {size / (1024*1024):.2f} MB' for file, size in report['size_info'].items() if size > 1024*1024)}

Generated by AI Trading Swarm Build System
"""
        
        with open(self.dist_dir / "BUILD_REPORT.txt", 'w') as f:
            f.write(report_text)

def main():
    """Main build function"""
    parser = argparse.ArgumentParser(description="Build AI Trading Swarm executable")
    parser.add_argument('--output', '-o', default='AI_Trading_Swarm', 
                       help='Output executable name')
    parser.add_argument('--install-deps', action='store_true',
                       help='Install missing dependencies')
    parser.add_argument('--no-installer', action='store_true',
                       help='Skip installer creation')
    parser.add_argument('--portable', action='store_true',
                       help='Create portable version')
    parser.add_argument('--clean', action='store_true',
                       help='Clean previous builds')
    parser.add_argument('--check-only', action='store_true',
                       help='Only check dependencies without building')
    
    args = parser.parse_args()
    
    # Create builder instance
    builder = ExecutableBuilder()
    
    print("AI Trading Swarm - Executable Builder")
    print("=====================================")
    print(f"Platform: {builder.platform} ({builder.architecture})")
    print(f"Python: {builder.python_version}")
    print()
    
    # Check dependencies
    print("Checking dependencies...")
    dep_check = builder.check_dependencies()
    
    if dep_check['missing_packages']:
        print(f"Missing packages: {len(dep_check['missing_packages'])}")
        for pkg in dep_check['missing_packages']:
            print(f"  - {pkg}")
    
    if dep_check['version_conflicts']:
        print(f"Version conflicts: {len(dep_check['version_conflicts'])}")
        for conflict in dep_check['version_conflicts']:
            print(f"  - {conflict}")
    
    if dep_check['warnings']:
        print(f"Warnings: {len(dep_check['warnings'])}")
        for warning in dep_check['warnings']:
            print(f"  - {warning}")
    
    if args.check_only:
        return dep_check['can_build']
    
    # Install dependencies if requested
    if args.install_deps and dep_check['missing_packages']:
        print("\nInstalling missing dependencies...")
        if not builder.install_dependencies():
            print("✗ Failed to install dependencies")
            return False
    
    # Check if we can build
    if not dep_check['can_build']:
        print("\n✗ Cannot build due to missing critical dependencies")
        print("Use --install-deps to install missing packages")
        return False
    
    # Build executable
    start_time = datetime.now()
    
    print(f"\nBuilding executable: {args.output}")
    build_success = builder.build_executable(args.output, clean=args.clean)
    
    # Find the built executable
    executable_path = None
    if build_success:
        # Look for the executable in dist directory
        for ext in ['.exe', '']:  # Windows has .exe extension
            potential_path = builder.dist_dir / f"{args.output}{ext}"
            if potential_path.exists():
                executable_path = str(potential_path)
                break
    
    # Create installer if requested
    if build_success and executable_path and not args.no_installer:
        print("\nCreating installer...")
        installer_success = builder.create_installer(executable_path, args.output)
        if not installer_success:
            print("⚠ Installer creation failed, but executable was built successfully")
    
    # Create portable version if requested
    if build_success and executable_path and args.portable:
        print("\nCreating portable version...")
        portable_success = builder.create_portable_version(executable_path, args.output)
        if not portable_success:
            print("⚠ Portable version creation failed")
    
    # Generate build report
    duration = (datetime.now() - start_time).total_seconds()
    report = builder.generate_build_report(build_success, duration)
    builder.save_build_report(report)
    
    print(f"\n{'='*50}")
    print(f"Build {'completed successfully' if build_success else 'failed'} in {duration:.2f} seconds")
    print(f"Output directory: {builder.dist_dir}")
    print(f"Build report: {builder.dist_dir / 'build_report.json'}")
    
    return build_success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)