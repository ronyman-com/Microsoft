import winreg
import subprocess
import ctypes
import ctypes.wintypes
import struct
import hashlib
import os
import logging
import platform
import win32com.client  # pip install pywin32
from typing import Dict, List, Optional, Tuple

class KeyRecoveryEngine:
    """Core engine for recovering product keys from Windows system"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    def get_windows_key(self) -> Dict[str, str]:
        """Get Windows key using multiple methods"""
        windows_keys = {}
        
        self.logger.info("Starting Windows key recovery...")
        
        # Method 1: Check activation status first
        activation_info = self._get_detailed_activation_info()
        windows_keys.update(activation_info)
        
        # Method 2: PowerShell for OEM keys
        ps_key = self._get_windows_key_powershell()
        if ps_key:
            windows_keys["PowerShell (OEM)"] = ps_key
        
        # Method 3: WMIC
        wmic_key = self._get_windows_key_wmic()
        if wmic_key:
            windows_keys["WMIC"] = wmic_key
            
        # Method 4: Registry decoding (for older Windows)
        reg_key = self._get_windows_key_registry()
        if reg_key:
            windows_keys["Registry Decode"] = reg_key
            
        # Method 5: Check BIOS for embedded key
        bios_key = self._get_windows_key_bios()
        if bios_key:
            windows_keys["BIOS Embedded"] = bios_key
            
        # Method 6: SLMGR command
        slmgr_key = self._get_windows_key_slmgr()
        if slmgr_key:
            windows_keys["SLMGR"] = slmgr_key
            
        # Method 7: WMI query
        wmi_key = self._get_windows_key_wmi()
        if wmi_key:
            windows_keys["WMI Query"] = wmi_key
            
        return windows_keys

    def _get_detailed_activation_info(self) -> Dict[str, str]:
        """Get detailed Windows activation information"""
        activation_info = {}
        
        try:
            # Method 1: Using slmgr.vbs
            result = subprocess.run(
                ['cscript', '//nologo', r'C:\Windows\System32\slmgr.vbs', '/dli'],
                capture_output=True, text=True, timeout=15
            )
            
            if result.returncode == 0:
                output = result.stdout
                if "License Status: Licensed" in output:
                    activation_info["Activation Status"] = "Activated (Licensed)"
                    
                    # Extract more details
                    if "Windows(R)" in output:
                        for line in output.split('\n'):
                            if "Windows(R)" in line:
                                activation_info["Edition"] = line.strip()
                                break
                
            # Method 2: PowerShell activation check
            ps_commands = [
                "Get-CimInstance -ClassName SoftwareLicensingProduct | Where-Object {$_.PartialProductKey} | Select-Object Name, LicenseStatus, Description",
                "(Get-CimInstance -ClassName SoftwareLicensingService).OA3xOriginalProductKey",
                "Get-WmiObject -Class SoftwareLicensingProduct | Where-Object {$_.LicenseStatus -eq 1} | Select-Object Name, Description"
            ]
            
            for cmd in ps_commands:
                try:
                    result = subprocess.run(
                        ['powershell', '-Command', cmd],
                        capture_output=True, text=True, timeout=10
                    )
                    if result.returncode == 0 and result.stdout.strip():
                        lines = result.stdout.strip().split('\n')
                        for line in lines:
                            if "Windows" in line and "LicenseStatus" not in line:
                                activation_info["PowerShell Info"] = line.strip()
                                break
                except:
                    continue
                    
            # Method 3: Check if digital license
            if self._check_digital_license():
                activation_info["License Type"] = "Digital License/Linked to Microsoft Account"
                
            # Method 4: Get product key ID (even if no recoverable key)
            product_id = self._get_windows_product_id()
            if product_id:
                activation_info["Product ID"] = product_id
                
        except Exception as e:
            self.logger.error(f"Activation info failed: {e}")
            activation_info["Activation Check"] = f"Error: {str(e)}"
            
        return activation_info

    def _get_windows_key_powershell(self) -> Optional[str]:
        """Extract Windows key using PowerShell with multiple approaches"""
        try:
            # Multiple PowerShell commands to try
            commands = [
                "(Get-WmiObject -query 'select * from SoftwareLicensingService').OA3xOriginalProductKey",
                "Get-WmiObject -Class SoftwareLicensingService | Select-Object -ExpandProperty OA3xOriginalProductKey",
                "(Get-CimInstance -ClassName SoftwareLicensingService).OA3xOriginalProductKey",
                "Get-CimInstance -ClassName SoftwareLicensingService | Select-Object -ExpandProperty OA3xOriginalProductKey",
                "(Get-WmiObject -Class SoftwareLicensingProduct | Where-Object {$_.PartialProductKey}).PartialProductKey",
            ]
            
            for cmd in commands:
                try:
                    result = subprocess.run(
                        ['powershell', '-Command', cmd],
                        capture_output=True, text=True, timeout=10, shell=True
                    )
                    
                    if result.returncode == 0 and result.stdout.strip():
                        key = result.stdout.strip()
                        if self._validate_key_format(key):
                            self.logger.info(f"Found Windows key via PowerShell: {key}")
                            return key
                        elif len(key) > 5:  # Might be partial key or other info
                            self.logger.info(f"PowerShell returned: {key}")
                except:
                    continue
                    
        except Exception as e:
            self.logger.error(f"PowerShell method failed: {e}")
            
        return None

    def _get_windows_key_wmic(self) -> Optional[str]:
        """Extract Windows key using WMIC"""
        try:
            # Try different WMIC queries
            wmic_queries = [
                ['wmic', 'path', 'SoftwareLicensingService', 'get', 'OA3xOriginalProductKey'],
                ['wmic', 'path', 'SoftwareLicensingProduct', 'get', 'PartialProductKey'],
                ['wmic', 'os', 'get', 'serialnumber']
            ]
            
            for query in wmic_queries:
                try:
                    result = subprocess.run(
                        query,
                        capture_output=True, text=True, timeout=10, shell=True
                    )
                    
                    if result.returncode == 0:
                        lines = result.stdout.strip().split('\n')
                        for line in lines:
                            key = line.strip()
                            if self._validate_key_format(key):
                                self.logger.info(f"Found Windows key via WMIC: {key}")
                                return key
                except:
                    continue
                        
        except Exception as e:
            self.logger.error(f"WMIC method failed: {e}")
            
        return None

    def _get_windows_key_bios(self) -> Optional[str]:
        """Try to extract key from BIOS/ACPI tables"""
        try:
            # Try to read from ACPI tables (requires admin)
            result = subprocess.run(
                ['powershell', '-Command', 'Get-WmiObject -Namespace root\wmi -Class MS_SystemInformation | Select-Object -ExpandProperty SystemSKU'],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0 and result.stdout.strip():
                sku = result.stdout.strip()
                return f"System SKU: {sku}"
                
        except Exception as e:
            self.logger.error(f"BIOS method failed: {e}")
            
        return None

    def _get_windows_key_slmgr(self) -> Optional[str]:
        """Try to get key using slmgr command"""
        try:
            result = subprocess.run(
                ['cscript', '//nologo', r'C:\Windows\System32\slmgr.vbs', '/dli'],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0:
                # Parse output for useful information
                output = result.stdout
                if "Product Key Channel:" in output:
                    for line in output.split('\n'):
                        if "Product Key Channel:" in line:
                            return f"License: {line.split('Product Key Channel:')[1].strip()}"
                            
        except Exception as e:
            self.logger.error(f"SLMGR method failed: {e}")
            
        return None

    def _get_windows_key_wmi(self) -> Optional[str]:
        """Use WMI to query product information"""
        try:
            import win32com.client
            wmi = win32com.client.GetObject("winmgmts:")
            
            # Query for product info
            products = wmi.InstancesOf("Win32_OperatingSystem")
            for product in products:
                if product.SerialNumber:
                    return f"Serial: {product.SerialNumber}"
                    
        except Exception as e:
            self.logger.error(f"WMI method failed: {e}")
            
        return None

    def _get_windows_key_registry(self) -> Optional[str]:
        """Decode Windows key from registry DigitalProductId - Enhanced version"""
        registry_paths = [
            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
            r"SOFTWARE\Microsoft\Windows\CurrentVersion",
            r"SOFTWARE\WOW6432Node\Microsoft\Windows NT\CurrentVersion"  # 32-bit on 64-bit
        ]
        
        for path in registry_paths:
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                    try:
                        digital_product_id, reg_type = winreg.QueryValueEx(key, "DigitalProductId")
                        if digital_product_id and len(digital_product_id) > 0:
                            decoded_key = self._decode_digital_product_id(digital_product_id)
                            if decoded_key:
                                self.logger.info(f"Decoded Windows key from registry {path}: {decoded_key}")
                                return decoded_key
                    except FileNotFoundError:
                        continue
                        
                    # Also try to get ProductId and other info
                    try:
                        product_id, _ = winreg.QueryValueEx(key, "ProductId")
                        if product_id:
                            self.logger.info(f"Found Product ID: {product_id}")
                    except FileNotFoundError:
                        pass
            except FileNotFoundError:
                continue
            except Exception as e:
                self.logger.error(f"Registry access failed for {path}: {e}")
                
        return None

    def _decode_digital_product_id(self, digital_product_id: bytes) -> Optional[str]:
        """Decode the DigitalProductId from registry"""
        try:
            if not digital_product_id or len(digital_product_id) < 67:
                return None
                
            # Product key character map
            char_map = "BCDFGHJKMPQRTVWXY2346789"
            key_chars = []
            
            # Extract the relevant part (bytes 52-67)
            product_id_section = list(digital_product_id[52:67])
            
            # Decode algorithm
            for i in range(24, -1, -1):
                current = 0
                for j in range(14, -1, -1):
                    current = (current * 256) ^ product_id_section[j]
                    product_id_section[j] = current // 24
                    current = current % 24
                key_chars.append(char_map[current])
            
            # Check Windows version for formatting
            version_byte = digital_product_id[66] if len(digital_product_id) > 66 else 0
            is_win8_or_later = (version_byte // 6) & 1
            
            if is_win8_or_later:
                # Windows 8+ format
                key = []
                for i in range(0, 25):
                    if i % 5 == 0 and i != 0:
                        key.append('-')
                    key.append(key_chars[i])
                result_key = ''.join(key)
            else:
                # Windows 7 and earlier format
                key = key_chars[::-1]
                result_key = '-'.join([''.join(key[i:i+5]) for i in range(0, 25, 5)])
            
            if self._validate_key_format(result_key):
                return result_key
                
        except Exception as e:
            self.logger.error(f"DigitalProductId decoding error: {e}")
            
        return None

    def _check_digital_license(self) -> bool:
        """Check if Windows is activated with digital license"""
        try:
            # Method 1: slmgr command
            result = subprocess.run(
                ['cscript', '//nologo', r'C:\Windows\System32\slmgr.vbs', '/dli'],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0:
                output = result.stdout.upper()
                if 'LICENSED' in output or 'DIGITAL LICENSE' in output:
                    return True
                    
            # Method 2: PowerShell check
            ps_cmd = "Get-CimInstance -ClassName SoftwareLicensingProduct | Where-Object {$_.PartialProductKey -and $_.LicenseStatus -eq 1}"
            result = subprocess.run(
                ['powershell', '-Command', ps_cmd],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0 and result.stdout.strip():
                return True
                
        except Exception as e:
            self.logger.error(f"Digital license check failed: {e}")
            
        return False

    def _get_windows_product_id(self) -> Optional[str]:
        """Get Windows Product ID from registry"""
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                              r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
                product_id, _ = winreg.QueryValueEx(key, "ProductId")
                return product_id
        except:
            return None

    def get_office_keys(self) -> Dict[str, str]:
        """Recover Microsoft Office product keys"""
        office_keys = {}
        
        self.logger.info("Scanning for Office keys...")
        
        # Scan different Office versions and locations
        office_scanners = [
            self._scan_office_registry,
            self._scan_office_click_to_run,
            self._scan_office_versions,
        ]
        
        for scanner in office_scanners:
            try:
                keys = scanner()
                office_keys.update(keys)
            except Exception as e:
                self.logger.error(f"Office scanner failed: {e}")
                
        return office_keys

    def _scan_office_registry(self) -> Dict[str, str]:
        """Scan Office registry locations"""
        office_keys = {}
        
        # Main Office registry paths
        office_paths = [
            r"SOFTWARE\Microsoft\Office",
            r"SOFTWARE\WOW6432Node\Microsoft\Office",  # 32-bit Office on 64-bit Windows
        ]
        
        for base_path in office_paths:
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base_path) as key:
                    i = 0
                    while True:
                        try:
                            version_key = winreg.EnumKey(key, i)
                            version_path = f"{base_path}\\{version_key}"
                            
                            # Check for Registration subkey
                            try:
                                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{version_path}\\Registration") as reg_key:
                                    j = 0
                                    while True:
                                        try:
                                            product_key = winreg.EnumKey(reg_key, j)
                                            product_path = f"{version_path}\\Registration\\{product_key}"
                                            
                                            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, product_path) as product_reg:
                                                # Try to get DigitalProductId
                                                try:
                                                    digital_product_id, _ = winreg.QueryValueEx(product_reg, "DigitalProductId")
                                                    if digital_product_id:
                                                        decoded_key = self._decode_digital_product_id(digital_product_id)
                                                        if decoded_key:
                                                            office_name = self._get_office_name(version_key)
                                                            office_keys[office_name] = decoded_key
                                                except FileNotFoundError:
                                                    pass
                                                    
                                                # Get product name
                                                try:
                                                    product_name, _ = winreg.QueryValueEx(product_reg, "ProductName")
                                                    office_keys[f"Office {version_key} Info"] = product_name
                                                except FileNotFoundError:
                                                    pass
                                                    
                                            j += 1
                                        except WindowsError:
                                            break
                            except FileNotFoundError:
                                pass
                                
                            i += 1
                        except WindowsError:
                            break
            except FileNotFoundError:
                continue
                
        return office_keys

    def _scan_office_click_to_run(self) -> Dict[str, str]:
        """Scan Click-to-Run Office installations"""
        office_keys = {}
        
        click_to_run_paths = [
            r"SOFTWARE\Microsoft\Office\ClickToRun",
            r"SOFTWARE\Microsoft\Office\16.0\ClickToRun",
            r"SOFTWARE\Microsoft\Office\15.0\ClickToRun",
        ]
        
        for path in click_to_run_paths:
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                    try:
                        product_name, _ = winreg.QueryValueEx(key, "ProductName")
                        office_keys["Office Click-to-Run"] = f"Subscription: {product_name}"
                    except FileNotFoundError:
                        pass
            except FileNotFoundError:
                continue
                
        return office_keys

    def _scan_office_versions(self) -> Dict[str, str]:
        """Scan specific Office version installations"""
        office_keys = {}
        
        office_versions = {
            "16.0": "Office 2016/2019/2021/365",
            "15.0": "Office 2013", 
            "14.0": "Office 2010",
            "12.0": "Office 2007",
            "11.0": "Office 2003"
        }
        
        for version, name in office_versions.items():
            paths = [
                f"SOFTWARE\\Microsoft\\Office\\{version}",
                f"SOFTWARE\\WOW6432Node\\Microsoft\\Office\\{version}",
            ]
            
            for path in paths:
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                        # Check if this Office version is installed
                        office_keys[f"Office {version}"] = f"Detected: {name}"
                except FileNotFoundError:
                    continue
                    
        return office_keys

    def _get_office_name(self, version: str) -> str:
        """Convert Office version number to name"""
        office_versions = {
            "16.0": "Office 2016/2019/2021/365",
            "15.0": "Office 2013", 
            "14.0": "Office 2010",
            "12.0": "Office 2007",
            "11.0": "Office 2003"
        }
        return office_versions.get(version, f"Office {version}")

    def get_system_info(self) -> Dict[str, str]:
        """Get comprehensive system information"""
        system_info = {}
        
        try:
            # Basic system info
            system_info["Computer Name"] = platform.node()
            system_info["Windows Version"] = f"{platform.system()} {platform.release()} {platform.version()}"
            system_info["Architecture"] = platform.architecture()[0]
            system_info["Processor"] = platform.processor() or "Unknown"
            
            # Windows edition and build
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, 
                                  r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
                    try:
                        product_name, _ = winreg.QueryValueEx(key, "ProductName")
                        system_info["Windows Edition"] = product_name
                    except FileNotFoundError:
                        pass
                        
                    try:
                        build_number, _ = winreg.QueryValueEx(key, "CurrentBuildNumber")
                        system_info["Build Number"] = build_number
                    except FileNotFoundError:
                        pass
            except Exception:
                pass
                
            # Activation status
            activation_status = self._get_activation_status()
            system_info["Activation Status"] = activation_status
            
        except Exception as e:
            self.logger.error(f"System info collection failed: {e}")
            system_info["Error"] = f"Could not collect system information: {e}"
            
        return system_info

    def _get_activation_status(self) -> str:
        """Get Windows activation status"""
        try:
            result = subprocess.run(
                ['cscript', '//nologo', r'C:\Windows\System32\slmgr.vbs', '/xpr'],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0:
                output = result.stdout
                if "permanently" in output.lower():
                    return "Activated (Permanent)"
                elif "licensed" in output.lower():
                    return "Activated"
                else:
                    return "Not Activated"
                    
        except Exception as e:
            self.logger.error(f"Activation check failed: {e}")
            
        return "Unknown"

    def get_all_keys(self) -> Dict[str, Dict[str, str]]:
        """Recover all possible product keys"""
        all_keys = {
            "Windows": {},
            "Office": {},
            "System Information": {}
        }
        
        self.logger.info("Starting comprehensive product key scan...")
        
        # Windows Keys with multiple methods
        windows_keys = self.get_windows_key()
        all_keys["Windows"] = windows_keys
        
        # Office Keys
        office_keys = self.get_office_keys()
        all_keys["Office"] = office_keys
        
        # System Information
        system_info = self.get_system_info()
        all_keys["System Information"] = system_info
        
        self.logger.info(f"Scan completed. Windows keys: {len(windows_keys)}, Office keys: {len(office_keys)}")
        
        return all_keys

    def _validate_key_format(self, key: str) -> bool:
        """Validate product key format"""
        if not key or len(key) < 10:
            return False
            
        # Remove dashes for validation
        clean_key = key.replace('-', '').replace(' ', '')
        
        # Check length (should be 25 characters for Microsoft keys)
        if len(clean_key) != 25:
            return False
            
        # Check if it contains only valid characters
        valid_chars = "BCDFGHJKMPQRTVWXY2346789"
        return all(c.upper() in valid_chars for c in clean_key)

    def export_keys_to_file(self, filename: str, keys_data: Dict[str, Dict[str, str]]) -> bool:
        """Export recovered keys to a text file"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("RecoverKeySoftware - Product Key Report\n")
                f.write("=" * 60 + "\n\n")
                
                for category, items in keys_data.items():
                    f.write(f"{category.upper()}:\n")
                    f.write("-" * 40 + "\n")
                    
                    if not items:
                        f.write("  No information found\n")
                    else:
                        for name, value in items.items():
                            f.write(f"  {name}: {value}\n")
                    f.write("\n")
                    
                f.write(f"Report generated on: {self._get_current_timestamp()}\n")
                f.write("Note: Keep this information secure!\n")
                
            self.logger.info(f"Keys exported to: {filename}")
            return True
        except Exception as e:
            self.logger.error(f"Error exporting to file: {e}")
            return False

    def _get_current_timestamp(self) -> str:
        """Get current timestamp for logging"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")