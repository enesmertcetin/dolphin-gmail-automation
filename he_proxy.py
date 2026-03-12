import json
import random
import asyncio
import aiohttp
import requests
from playwright.async_api import async_playwright
import time
import mysql.connector
from mysql.connector import Error
import string
import keyboard
import serial
import serial.tools.list_ports
import subprocess
import ctypes
from datetime import datetime
import psutil
import os
import shutil

# Global değişkenler
start_time_global = time.time()
HEADLESS_MODE = False  # Global headless mod değişkeni
USE_ARDUINO = False  # Arduino kullanım modu
MODEM_RESTART_INTERVAL = 1  # Modem kaç turda bir sıfırlanacak

# Arduino Leonardo bağlantısı
arduino_connection = None

# Config dosyasını yükle
def load_config():
    """config.json dosyasını yükler"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Config dosyası yüklenemedi: {e}")
        return None

# Global config
CONFIG = load_config()
if not CONFIG:
    print("❌ Config yüklenemedi, sistem durduruluyor!")
    exit(1)

# İstatistik değişkenleri
total_attempts = 0  # Sadece gerçek hesap açma denemeleri
successful_accounts = 0  # Başarıyla açılan hesaplar
verification_count = 0  # SMS/Telefon onayına düşen hesaplar

# Teknik hata sayaçları
timeout_errors = 0  # Profil timeout hataları
profile_errors = 0  # Profil oluşturma/başlatma hataları
cookie_errors = 0  # Cookie import hataları
other_errors = 0  # Diğer teknik hatalar

def print_header(text):
    """Başlık yazdırır"""
    print(f"\n{'='*80}")
    print(f"🎯 {text}")
    print(f"{'='*80}")

def print_step(step_num, text):
    """Adım yazdırır"""
    print(f"📋 ADIM {step_num}: {text}")

def print_success(text):
    """Başarı mesajı yazdırır"""
    print(f"✅ {text}")

def print_error(text):
    """Hata mesajı yazdırır"""
    print(f"❌ {text}")

def print_warning(text):
    """Uyarı mesajı yazdırır"""
    print(f"⚠️ {text}")

def print_info(text):
    """Bilgi mesajı yazdırır"""
    print(f"ℹ️ {text}")

def log_error_to_file(error_type, error_details, thread_num=None, account_data=None, technical_details=None):
    """Hataları detaylı olarak error_log.txt dosyasına yazar"""
    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log_entry = f"\n{'='*80}\n"
        log_entry += f"HATA ZAMANI: {timestamp}\n"
        log_entry += f"HATA TİPİ: {error_type}\n"
        
        if thread_num:
            log_entry += f"THREAD: {thread_num}\n"
        
        if account_data:
            log_entry += f"HESAP ID: {account_data.get('id', 'Bilinmiyor')}\n"
            log_entry += f"HESAP LINK: {account_data.get('link', 'Bilinmiyor')[:100]}...\n"
            
            # Cookie bilgisi (sadece boyutu)
            cookie_data = account_data.get('cookie', '')
            if isinstance(cookie_data, str):
                cookie_size = len(cookie_data)
            elif isinstance(cookie_data, list):
                cookie_size = len(str(cookie_data))
            else:
                cookie_size = 0
            log_entry += f"COOKIE BOYUTU: {cookie_size} karakter\n"
        
        log_entry += f"HATA DETAYI: {error_details}\n"
        
        # Teknik detayları ekle
        if technical_details:
            log_entry += f"TEKNİK DETAYLAR:\n"
            for key, value in technical_details.items():
                log_entry += f"  {key}: {value}\n"
        
        # Sistem bilgileri
        try:
            import psutil
            cpu_percent = psutil.cpu_percent()
            memory_info = psutil.virtual_memory()
            log_entry += f"CPU KULLANIMI: %{cpu_percent}\n"
            log_entry += f"RAM KULLANIMI: %{memory_info.percent} ({memory_info.used // (1024**3)}GB / {memory_info.total // (1024**3)}GB)\n"
        except:
            pass
        
        # Browser süreçleri
        try:
            anty_processes = []
            for proc in psutil.process_iter(['pid', 'name', 'memory_info']):
                proc_name = proc.info['name'].lower()
                if 'anty' in proc_name or 'chrome' in proc_name:
                    memory_mb = proc.info['memory_info'].rss // (1024**2) if proc.info['memory_info'] else 0
                    anty_processes.append(f"{proc.info['name']} (PID: {proc.info['pid']}, RAM: {memory_mb}MB)")
            
            if anty_processes:
                log_entry += f"BROWSER SÜREÇLERİ ({len(anty_processes)} adet):\n"
                for proc_info in anty_processes[:10]:  # Max 10 süreç göster
                    log_entry += f"  - {proc_info}\n"
        except:
            pass
        
        log_entry += f"{'='*80}\n"
        
        # Dosyaya yaz
        with open('error_log.txt', 'a', encoding='utf-8') as f:
            f.write(log_entry)
            
    except Exception as e:
        print(f"❌ Error log yazma hatası: {e}")

def print_stats():
    """Detaylı istatistikleri yazdırır"""
    global total_attempts, successful_accounts, verification_count
    global timeout_errors, profile_errors, cookie_errors, other_errors, start_time_global
    
    elapsed_time = time.time() - start_time_global
    elapsed_minutes = elapsed_time / 60
    
    print(f"\n📊 İSTATİSTİKLER:")
    
    if total_attempts > 0:
        success_rate = round((successful_accounts / total_attempts) * 100, 1)
        
        # Ortalama hesap açma süresi (dakika)
        if successful_accounts > 0:
            avg_time_per_account = elapsed_minutes / successful_accounts
        else:
            avg_time_per_account = 0
        
        print(f"   🎯 Toplam Deneme: {total_attempts}")
        print(f"   ✅ Başarılı: {successful_accounts}")
        print(f"   📈 Başarı Oranı: %{success_rate}")
        print(f"   📱 SMS/Telefon Onayı: {verification_count}")
        print(f"   ⏱️ Geçen Süre: {elapsed_minutes:.1f} dakika")
        if successful_accounts > 0:
            print(f"   🚀 Ortalama: {avg_time_per_account:.1f} dk/hesap")
    else:
        print(f"   🎯 Henüz hesap açma denemesi yok")
    
    # Teknik hatalar
    total_tech_errors = timeout_errors + profile_errors + cookie_errors + other_errors
    if total_tech_errors > 0:
        print(f"\n🔧 TEKNİK HATALAR:")
        print(f"   ⏰ Timeout: {timeout_errors}")
        print(f"   🔧 Profil: {profile_errors}")
        print(f"   🍪 Cookie: {cookie_errors}")
        print(f"   ❓ Diğer: {other_errors}")
        print(f"   📊 Toplam: {total_tech_errors}")

def log_with_time(message):
    """Mesajı saat ile birlikte yazdırır"""
    current_time = datetime.now().strftime("%H:%M:%S")
    print(f"[{current_time}] {message}")

def activate_browser_window():
    """Browser penceresini aktif hale getirir"""
    try:
        user32 = ctypes.windll.user32
        target_windows = []
        
        def enum_windows_proc(hwnd, lParam):
            if user32.IsWindowVisible(hwnd):
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buffer, length + 1)
                    window_title = buffer.value
                    
                    if 'anty' in window_title.lower():
                        target_windows.append((hwnd, window_title))
            return True
        
        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_int))
        user32.EnumWindows(EnumWindowsProc(enum_windows_proc), 0)
        
        if target_windows:
            # Google Hesabı oluştur içeren pencereyi öncelikle ara
            for hwnd, title in target_windows:
                if 'google hesabı oluştur' in title.lower() or 'create account' in title.lower():
                    user32.SetForegroundWindow(hwnd)
                    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                    user32.SetFocus(hwnd)
                    log_with_time(f"✅ Google hesap penceresi aktif hale getirildi: {title}")
                    return True
            
            # Eğer Google hesap penceresi bulunamazsa, Dolphin{anty} olmayan ilk pencereyi seç
            for hwnd, title in target_windows:
                if 'dolphin{anty}' not in title.lower():
                    user32.SetForegroundWindow(hwnd)
                    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                    user32.SetFocus(hwnd)
                    log_with_time(f"✅ Browser penceresi aktif hale getirildi: {title}")
                    return True
            
            # Son çare olarak ilk pencereyi seç
            hwnd, title = target_windows[0]
            user32.SetForegroundWindow(hwnd)
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            user32.SetFocus(hwnd)
            log_with_time(f"✅ Browser penceresi aktif hale getirildi: {title}")
            return True
        else:
            log_with_time(f"⚠️ Anty penceresi bulunamadı")
            return False
            
    except Exception as e:
        log_with_time(f"❌ Pencere aktivasyon hatası: {e}")
        return False

def load_proxies():
    """proxyler.txt dosyasından proxy listesini yükler"""
    try:
        with open('proxyler.txt', 'r', encoding='utf-8') as f:
            proxies = []
            for line in f:
                line = line.strip()
                if line and ':' in line:
                    parts = line.split(':')
                    if len(parts) == 2:
                        # ip:port formatı
                        ip, port = parts
                        proxies.append({
                            'host': ip.strip(), 
                            'port': port.strip(),
                            'has_auth': False
                        })
                    elif len(parts) == 4:
                        # ip:port:username:password veya ip:port:user:pass formatı
                        ip, port, username, password = parts
                        proxies.append({
                            'host': ip.strip(), 
                            'port': port.strip(),
                            'username': username.strip(),
                            'password': password.strip(),
                            'has_auth': True
                        })
                    else:
                        print_warning(f"Geçersiz proxy formatı: {line}")
            return proxies
    except Exception as e:
        print_error(f"Proxy dosyası yüklenemedi: {e}")
        return []

def get_random_proxy():
    """Rastgele bir proxy döner"""
    proxies = load_proxies()
    if not proxies:
        return None
    return random.choice(proxies)

def find_arduino_leonardo():
    """Arduino Leonardo'yu bulur ve bağlantı kurar"""
    global arduino_connection
    
    try:
        # Manuel port öncelikli deneme
        if CONFIG.get('arduino', {}).get('manual_port'):
            manual_port = CONFIG['arduino']['manual_port']
            try:
                log_with_time(f"🔍 Manuel port deneniyor: {manual_port}")
                arduino_connection = serial.Serial(
                    manual_port, 
                    CONFIG['arduino'].get('baud_rate', 9600), 
                    timeout=CONFIG['arduino'].get('timeout', 2)
                )
                time.sleep(2)
                log_with_time(f"✅ Arduino Leonardo manuel port ile bağlandı: {manual_port}")
                return True
            except Exception as e:
                log_with_time(f"⚠️ Manuel port ({manual_port}) bağlantı hatası: {e}")
        
        # Otomatik algılama
        log_with_time("🔍 Otomatik Arduino arama başlıyor...")
        ports = serial.tools.list_ports.comports()
        
        # Arduino Leonardo vendor ID'leri ile ara
        vendor_ids = ["2341", "2A03"]  # Arduino vendor ID'leri
        for port in ports:
            for vendor_id in vendor_ids:
                if vendor_id in str(port.hwid):
                    try:
                        log_with_time(f"🔍 Vendor ID ile bulundu: {port.device} ({vendor_id})")
                        arduino_connection = serial.Serial(port.device, 9600, timeout=2)
                        time.sleep(2)
                        log_with_time(f"✅ Arduino Leonardo otomatik bulundu: {port.device}")
                        return True
                    except Exception as e:
                        log_with_time(f"⚠️ Arduino bağlantı hatası ({port.device}): {e}")
                        continue
        
        # Açıklama ile ara
        descriptions = ["Arduino", "Leonardo"]
        for port in ports:
            for description in descriptions:
                if description in str(port.description):
                    try:
                        log_with_time(f"🔍 Açıklama ile bulundu: {port.device} ({description})")
                        arduino_connection = serial.Serial(port.device, 9600, timeout=2)
                        time.sleep(2)
                        log_with_time(f"✅ Arduino Leonardo otomatik bulundu: {port.device}")
                        return True
                    except Exception as e:
                        log_with_time(f"⚠️ Arduino bağlantı hatası ({port.device}): {e}")
                        continue
        
        # Tüm portları listele (debug için)
        log_with_time("🔍 Bulunan tüm portlar:")
        for port in ports:
            log_with_time(f"   - {port.device}: {port.description} (HWID: {port.hwid})")
        
        log_with_time("❌ Arduino Leonardo bulunamadı!")
        return False
        
    except Exception as e:
        log_with_time(f"❌ Arduino arama hatası: {e}")
        return False

def arduino_type_char(char, max_retries=2):
    """Arduino Leonardo ile güvenli karakter yazma (retry ile)"""
    global arduino_connection
    
    if not arduino_connection:
        return False
    
    for attempt in range(max_retries):
        try:
            command = f"TYPE:{char}\n"
            arduino_connection.write(command.encode())
            response = arduino_connection.readline().decode().strip()
            
            if response == "OK":
                return True
            else:
                # Başarısız olursa kısa bekle ve tekrar dene
                if attempt < max_retries - 1:
                    time.sleep(0.1)
                    continue
                return False
                
        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(0.1)
                continue
            return False
    
    return False

def arduino_press_key(key):
    """Arduino Leonardo ile özel tuş basma (TAB, ENTER, vb.)"""
    global arduino_connection
    
    if not arduino_connection:
        return False
    
    try:
        # Basit komut formatı kullan
        command = f"{key}\n"
        arduino_connection.write(command.encode())
        response = arduino_connection.readline().decode().strip()
        
        if response == "OK":
            return True
        else:
            return False
            
    except Exception as e:
        return False

def toggle_airplane_mode():
    """Telefonu uçak moduna alıp çıkarır - IP değiştirmek için"""
    
    target_device = CONFIG['adb']['device_id']
    
    try:
        print_info("📱 Uçak modu açılıyor...")
        
        # Uçak modunu aç
        cmd1 = ['adb', '-s', target_device, 'shell', 'su', '-c', 'settings put global airplane_mode_on 1']
        result1 = subprocess.run(cmd1, capture_output=True, text=True, timeout=10)
        
        cmd2 = ['adb', '-s', target_device, 'shell', 'su', '-c', 'am broadcast -a android.intent.action.AIRPLANE_MODE --ez state true']
        result2 = subprocess.run(cmd2, capture_output=True, text=True, timeout=10)
        
        # 2 saniye bekle
        time.sleep(2)
        
        print_info("📱 Uçak modu kapatılıyor...")
        
        # Uçak modunu kapat
        cmd3 = ['adb', '-s', target_device, 'shell', 'su', '-c', 'settings put global airplane_mode_on 0']
        result3 = subprocess.run(cmd3, capture_output=True, text=True, timeout=10)
        
        cmd4 = ['adb', '-s', target_device, 'shell', 'su', '-c', 'am broadcast -a android.intent.action.AIRPLANE_MODE --ez state false']
        result4 = subprocess.run(cmd4, capture_output=True, text=True, timeout=10)
        
        print_success("✅ IP değiştirildi (uçak modu toggle)")
        return True
        
    except Exception as e:
        print_error(f"Uçak modu toggle hatası: {e}")
        return False

async def restart_modem_ip():
    """Modem restart ile IP değiştirir - 192.168.1.1 yönetim paneli üzerinden"""
    
    try:
        print_info("🌐 Modem restart işlemi başlatılıyor...")
        
        async with async_playwright() as p:
            # Headless açık - SSL hatalarını ignore et
            browser = await p.chromium.launch(headless=True, args=['--ignore-certificate-errors'])
            page = await browser.new_page()
            
            try:
                # Modem yönetim paneline git
                print_info("📡 Modem yönetim paneline bağlanılıyor (192.168.1.1)...")
                await page.goto("http://192.168.1.1")
                await asyncio.sleep(2)
                print_info("✅ HTTP bağlantısı başarılı")
                
                # Username ve password girişi (basit selector'lar)
                print_info("👤 Kullanıcı adı giriliyor...")
                await page.fill('input[type="text"]', "admin")
                
                print_info("🔑 Şifre giriliyor...")
                await page.fill('input[type="password"]', "814571eNs.")
                
                # Login butonu
                print_info("🔐 Giriş yapılıyor...")
                await page.click('button, input[type="submit"]')
                await asyncio.sleep(3)
                
                # Yönetim ve Tanı menüsü
                print_info("⚙️ Yönetim ve Tanı menüsüne gidiliyor...")
                await page.click('text="Yönetim ve Tanı"')
                await asyncio.sleep(2)
                
                # Sistem Yönetimi
                print_info("🔧 Sistem Yönetimi menüsüne gidiliyor...")
                await page.click('text="Sistem Yönetimi"')
                await asyncio.sleep(2)
                
                # Restart butonu
                print_info("🔄 Modem restart başlatılıyor...")
                await page.click('text="Yeniden Önyükle"')
                await asyncio.sleep(1)
                
                # OK butonu
                print_info("✅ Restart onaylanıyor...")
                await page.click('text="OK"')
                
                print_info("⏳ Modem restart edildi, 75 saniye bekleniyor...")
                await asyncio.sleep(15)  # Kısa bekle
                
            except Exception as e:
                print_error(f"Modem yönetim paneli hatası: {e}")
                return False
            finally:
                await browser.close()
        
        # 60 saniye daha bekle (toplam 75 saniye)
        await asyncio.sleep(50)
        
        print_success("✅ IP değiştirildi (modem restart)")
        return True
        
    except Exception as e:
        print_error(f"Modem restart hatası: {e}")
        return False

async def reset_mobile_proxy_ip():
    """Mobil proxy IP sıfırlama - Config'den URL ile GET isteği"""
    
    try:
        ip_reset_url = CONFIG.get('mobile_proxy', {}).get('ip_reset_url')
        timeout_seconds = CONFIG.get('mobile_proxy', {}).get('timeout', 10)
        
        if not ip_reset_url:
            print_error("Mobil proxy IP sıfırlama URL'i config.json'da bulunamadı!")
            return False
        
        print_info("📱 Mobil proxy IP sıfırlanıyor...")
        print_info(f"🔗 URL: {ip_reset_url}")
        
        # Timeout ayarlı HTTP isteği
        timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(ip_reset_url) as response:
                if response.status == 200:
                    response_text = await response.text()
                    print_success("✅ Mobil proxy IP sıfırlama başarılı!")
                    time.sleep(7)

                    print_info(f"📄 Response: {response_text[:100]}...")
                    
                    # Kısa bekleme - IP değişimi için
                    await asyncio.sleep(CONFIG.get('delays', {}).get('ip_change_wait', 2))
                    return True
                else:
                    print_error(f"❌ HTTP {response.status} - Mobil proxy IP sıfırlama başarısız")
                    return False
        
    except asyncio.TimeoutError:
        print_error(f"❌ Mobil proxy IP sıfırlama timeout ({timeout_seconds} saniye)")
        return False
    except Exception as e:
        print_error(f"❌ Mobil proxy IP sıfırlama hatası: {e}")
        return False

async def create_proxy_in_dolphin(api_token: str, proxy_data):
    """Dolphin Anty'de proxy oluşturur"""
    
    url = "https://dolphin-anty-api.com/proxy"
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    
    # Proxy adı oluştur
    proxy_name = f"Proxy-{random.randint(1000, 9999)}"
    
    payload = {
        'type': 'http',
        'host': proxy_data['host'],
        'port': proxy_data['port'],
        'name': proxy_name
    }
    
    # Username ve password varsa ekle
    if proxy_data.get('has_auth', False):
        payload['login'] = proxy_data['username']
        payload['password'] = proxy_data['password']
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=payload) as response:
                response_text = await response.text()
                
                if response.status == 200:
                    try:
                        result = await response.json()
                    except Exception as json_error:
                        technical_details = {
                            "SEBEP": "JSON Parse hatası (proxy response)",
                            "HTTP_CODE": response.status,
                            "RESPONSE_TEXT": response_text[:500],
                            "JSON_ERROR": str(json_error),
                            "REQUEST_URL": url,
                            "REQUEST_PAYLOAD": str(payload),
                            "REQUEST_HEADERS": str(headers)
                        }
                        log_error_to_file("PROXY_OLUSTURMA_HATASI", "Proxy response JSON parse hatası", technical_details=technical_details)
                        return None
                    
                    if 'data' in result:
                        proxy_id = result['data']['id']
                        return proxy_id
                    else:
                        technical_details = {
                            "SEBEP": "API response data eksik",
                            "HTTP_CODE": response.status,
                            "RESPONSE_JSON": str(result),
                            "REQUEST_URL": url,
                            "REQUEST_PAYLOAD": str(payload),
                            "PROXY_HOST": proxy_data['host'],
                            "PROXY_PORT": proxy_data['port']
                        }
                        log_error_to_file("PROXY_OLUSTURMA_HATASI", "Proxy oluşturma başarısız", technical_details=technical_details)
                        return None
                else:
                    technical_details = {
                        "SEBEP": f"HTTP {response.status} hatası",
                        "HTTP_CODE": response.status,
                        "RESPONSE_TEXT": response_text[:500],
                        "REQUEST_URL": url,
                        "REQUEST_PAYLOAD": str(payload),
                        "REQUEST_HEADERS": str(headers),
                        "PROXY_HOST": proxy_data['host'],
                        "PROXY_PORT": proxy_data['port']
                    }
                    log_error_to_file("PROXY_OLUSTURMA_HATASI", f"Proxy oluşturma HTTP hatası: {response.status}", technical_details=technical_details)
                    return None
    except Exception as e:
        technical_details = {
            "SEBEP": "Proxy oluşturma genel hatası",
            "ERROR": str(e),
            "ERROR_TYPE": str(type(e)),
            "REQUEST_URL": url,
            "REQUEST_PAYLOAD": str(payload),
            "PROXY_HOST": proxy_data['host'],
            "PROXY_PORT": proxy_data['port']
        }
        log_error_to_file("PROXY_OLUSTURMA_HATASI", f"Proxy oluşturma hatası: {e}", technical_details=technical_details)
        return None

async def delete_proxy_from_dolphin(api_token: str, proxy_id):
    """Dolphin Anty'den proxy siler"""
    
    url = f"https://dolphin-anty-api.com/proxy/{proxy_id}"
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.delete(url, headers=headers) as response:
                if response.status == 200:
                    return True
                else:
                    return False
    except Exception:
        return False

def get_database_connection():
    """Veritabanı bağlantısı oluşturur"""
    try:
        connection = mysql.connector.connect(**CONFIG['database']['basla'])
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"❌ Veritabanı bağlantı hatası: {e}")
        return None

def get_available_account():
    """kullanım=0 olan rastgele bir hesap getirir ve direkt siler - Thread-safe"""
    connection = get_database_connection()
    if not connection:
        return None
    
    try:
        cursor = connection.cursor(dictionary=True)
        
        # Önce hesabı al
        cursor.execute("""
            SELECT * FROM hesaplar 
            WHERE kullanim = 0 
            ORDER BY id DESC 
            LIMIT 1
        """)
        account = cursor.fetchone()
        
        if account:
            # Hesabı direkt sil
            cursor.execute("DELETE FROM hesaplar WHERE id = %s", (account['id'],))
            if cursor.rowcount > 0:
                connection.commit()
                return account
            else:
                # Başka thread tarafından silinmiş
                connection.commit()
                return None
        else:
            # Hiç hesap bulunamadı
            connection.commit()
            return None
            
    except Error as e:
        print_error(f"Veritabanı sorgu hatası: {e}")
        if connection.is_connected():
            connection.rollback()
        return None
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

def release_account(account_id):
    """Hesabı tekrar kullanılabilir yapar (kullanım=0)"""
    connection = get_database_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        cursor.execute("UPDATE hesaplar SET kullanim = 0 WHERE id = %s", (account_id,))
        connection.commit()
        return True
    except Error as e:
        print_error(f"Hesap serbest bırakma hatası: {e}")
        return False
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

def delete_account_from_basla(account_id):
    """Hesabı basla veritabanından siler"""
    connection = get_database_connection()
    if not connection:
        return False
    
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM hesaplar WHERE id = %s", (account_id,))
        connection.commit()
        return True
    except Error as e:
        print_error(f"Hesap silme hatası: {e}")
        return False
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

def save_account_to_s20(mail: str, password: str, recovery_email: str):
    """Hesap bilgilerini s20 veritabanına kaydeder"""
    
    try:
        connection = mysql.connector.connect(**CONFIG['database']['s20'])
        if connection.is_connected():
            cursor = connection.cursor()
            
            insert_query = "INSERT INTO hesaplar (mail, parola, kurtarma) VALUES (%s, %s, %s)"
            values = (mail, password, recovery_email)
            
            cursor.execute(insert_query, values)
            connection.commit()
            
            return True
            
    except Error as e:
        print(f"❌ s20 veritabanı hatası: {e}")
        return False
    finally:
        if connection and connection.is_connected():
            cursor.close()
            connection.close()

def generate_random_password():
    """Güvenli şifre üretir"""
    
    lowercase = 'abcdefghjklmnopqrstuvwxyz'  # i çıkarıldı
    uppercase = 'ABCDEFGHJKLMNOPQRSTUVWXYZ'  # I çıkarıldı
    digits = '23456789'  # 0, 1 çıkarıldı (karışıklık önlemi)
    
    password = [
        random.choice(lowercase),
        random.choice(uppercase), 
        random.choice(digits)
    ]
    
    all_chars = lowercase + uppercase + digits
    remaining_length = random.randint(5, 7)
    
    for _ in range(remaining_length):
        password.append(random.choice(all_chars))
    
    random.shuffle(password)
    return ''.join(password)

def validate_cookie_data_in_database(account_data):
    """Veritabanından gelen cookie verisini validate et"""
    
    if not account_data or 'cookie' not in account_data:
        return False
    
    cookie_data = account_data['cookie']
    
    if not cookie_data:
        return False
    
    if isinstance(cookie_data, str):
        if not cookie_data.strip():
            return False
            
        # JSON format kontrolü
        try:
            parsed = json.loads(cookie_data)
            if not isinstance(parsed, list):
                return False
            if len(parsed) == 0:
                return False
            return True
        except json.JSONDecodeError:
            return False
    
    elif isinstance(cookie_data, list):
        if len(cookie_data) == 0:
            return False
        return True
    
    else:
        return False

def import_cookie_to_profile(profile_id, cookies_data, max_retries=1):
    """Geliştirilmiş cookie import fonksiyonu - retry mekanizması ile + Error logging"""
    
    if not cookies_data:
        technical_details = {
            "SEBEP": "Cookie verisi boş",
            "PROFILE_ID": profile_id,
            "COOKIE_DATA_TYPE": str(type(cookies_data))
        }
        log_error_to_file("COOKIE_IMPORT_HATASI", "Cookie verisi boş", technical_details=technical_details)
        return False
    
    # Cookie verisini validate et
    try:
        if isinstance(cookies_data, str):
            if not cookies_data.strip():
                technical_details = {
                    "SEBEP": "Cookie string boş",
                    "PROFILE_ID": profile_id,
                    "COOKIE_LENGTH": len(cookies_data)
                }
                log_error_to_file("COOKIE_IMPORT_HATASI", "Cookie string boş", technical_details=technical_details)
                return False
            cookies_json = json.loads(cookies_data)
        else:
            cookies_json = cookies_data
            
        if not isinstance(cookies_json, list) or len(cookies_json) == 0:
            technical_details = {
                "SEBEP": "Cookie JSON formatı geçersiz",
                "PROFILE_ID": profile_id,
                "COOKIE_TYPE": str(type(cookies_json)),
                "COOKIE_LENGTH": len(cookies_json) if isinstance(cookies_json, list) else "N/A"
            }
            log_error_to_file("COOKIE_IMPORT_HATASI", "Cookie JSON formatı geçersiz", technical_details=technical_details)
            return False
        
    except json.JSONDecodeError as e:
        technical_details = {
            "SEBEP": "JSON Parse hatası",
            "PROFILE_ID": profile_id,
            "JSON_ERROR": str(e),
            "COOKIE_PREVIEW": cookies_data[:200] if isinstance(cookies_data, str) else str(cookies_data)[:200]
        }
        log_error_to_file("COOKIE_IMPORT_HATASI", "Cookie JSON parse hatası", technical_details=technical_details)
        print_error("Cookie JSON parse hatası")
        return False
    except Exception as e:
        technical_details = {
            "SEBEP": "Cookie validation genel hatası",
            "PROFILE_ID": profile_id,
            "ERROR": str(e),
            "COOKIE_TYPE": str(type(cookies_data))
        }
        log_error_to_file("COOKIE_IMPORT_HATASI", "Cookie validation hatası", technical_details=technical_details)
        print_error("Cookie validation hatası")
        return False
    
    url = "http://localhost:3001/v1.0/cookies/import"
    
    payload = {
        "cookies": cookies_json,
        "profileId": profile_id,
        "transfer": 0,
        "cloudSyncDisabled": False
    }
    
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    # Retry mekanizması
    last_error = None
    for attempt in range(max_retries):
        try:
            # Profil hazır olması için kısa bekleme
            if attempt > 0:
                time.sleep(random.uniform(2, 5))
            
            response = requests.post(
                url, 
                headers=headers, 
                data=json.dumps(payload),
                timeout=60
            )
            
            if response.status_code == 200:
                return True
                    
            elif response.status_code == 500:
                last_error = {
                    "SEBEP": "HTTP 500 - Server Error",
                    "PROFILE_ID": profile_id,
                    "HTTP_CODE": response.status_code,
                    "RESPONSE_TEXT": response.text[:500],
                    "ATTEMPT": f"{attempt + 1}/{max_retries}",
                    "URL": url
                }
                if attempt == max_retries - 1:
                    log_error_to_file("COOKIE_IMPORT_HATASI", f"HTTP 500 - Cookie import başarısız ({max_retries} deneme)", technical_details=last_error)
                    print_error(f"HTTP 500 - Cookie import başarısız ({max_retries} deneme)")
                    return False
                continue
                    
            elif response.status_code == 404:
                technical_details = {
                    "SEBEP": "Profil bulunamadı",
                    "PROFILE_ID": profile_id,
                    "HTTP_CODE": response.status_code,
                    "RESPONSE_TEXT": response.text[:500],
                    "URL": url
                }
                log_error_to_file("COOKIE_IMPORT_HATASI", "Profil bulunamadı", technical_details=technical_details)
                print_error("Profil bulunamadı")
                return False
                
            elif response.status_code == 400:
                technical_details = {
                    "SEBEP": "Geçersiz cookie verisi (HTTP 400)",
                    "PROFILE_ID": profile_id,
                    "HTTP_CODE": response.status_code,
                    "RESPONSE_TEXT": response.text[:500],
                    "PAYLOAD_SIZE": len(json.dumps(payload)),
                    "COOKIE_COUNT": len(cookies_json)
                }
                log_error_to_file("COOKIE_IMPORT_HATASI", "Geçersiz cookie verisi", technical_details=technical_details)
                print_error("Geçersiz cookie verisi")
                return False
                
            else:
                last_error = {
                    "SEBEP": f"HTTP {response.status_code} - Beklenmeyen yanıt",
                    "PROFILE_ID": profile_id,
                    "HTTP_CODE": response.status_code,
                    "RESPONSE_TEXT": response.text[:500],
                    "ATTEMPT": f"{attempt + 1}/{max_retries}",
                    "URL": url
                }
                if 500 <= response.status_code < 600 and attempt < max_retries - 1:
                    continue
                else:
                    log_error_to_file("COOKIE_IMPORT_HATASI", f"HTTP {response.status_code} - Cookie import hatası", technical_details=last_error)
                    print_error(f"HTTP {response.status_code} - Cookie import hatası")
                    return False
            
        except requests.exceptions.Timeout:
            last_error = {
                "SEBEP": "Request Timeout (30 saniye)",
                "PROFILE_ID": profile_id,
                "ATTEMPT": f"{attempt + 1}/{max_retries}",
                "URL": url,
                "TIMEOUT_DURATION": "30 saniye"
            }
            if attempt == max_retries - 1:
                log_error_to_file("COOKIE_IMPORT_HATASI", "Cookie import timeout", technical_details=last_error)
                print_error("Cookie import timeout")
                return False
            continue
                
        except requests.exceptions.ConnectionError as e:
            last_error = {
                "SEBEP": "Dolphin Anty bağlantı hatası",
                "PROFILE_ID": profile_id,
                "CONNECTION_ERROR": str(e),
                "ATTEMPT": f"{attempt + 1}/{max_retries}",
                "URL": url
            }
            if attempt == max_retries - 1:
                log_error_to_file("COOKIE_IMPORT_HATASI", "Dolphin Anty bağlantı hatası", technical_details=last_error)
                print_error("Dolphin Anty bağlantı hatası")
                return False
            time.sleep(3)
            continue
                
        except Exception as e:
            last_error = {
                "SEBEP": "Cookie import genel hatası",
                "PROFILE_ID": profile_id,
                "ERROR": str(e),
                "ERROR_TYPE": str(type(e)),
                "ATTEMPT": f"{attempt + 1}/{max_retries}",
                "URL": url
            }
            if attempt == max_retries - 1:
                log_error_to_file("COOKIE_IMPORT_HATASI", f"Cookie import hatası: {e}", technical_details=last_error)
                print_error(f"Cookie import hatası: {e}")
                return False
            continue
    
    return False

async def fetch_random_webgl_fingerprint(api_token: str, platform: str = "windows"):
    """Dolphin Anty API'sinden rastgele WebGL fingerprint çeker"""
    
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        webgl_url = f"https://anty-api.com/fingerprints/webgl?browser_type=anty&platform={platform}"
        
        # DNS timeout ve connection timeout ekle
        timeout = aiohttp.ClientTimeout(total=10, connect=3)
        connector = aiohttp.TCPConnector(ttl_dns_cache=300, use_dns_cache=True)
        
        async with aiohttp.ClientSession(timeout=timeout, connector=connector) as session:
            async with session.get(webgl_url, headers=headers) as response:
                if response.status == 200:
                    webgl_data = await response.json()
                    
                    if webgl_data and 'webgl_unmasked_vendor' in webgl_data and 'webgl_unmasked_renderer' in webgl_data:
                        return {
                            'vendor': webgl_data['webgl_unmasked_vendor'],
                            'renderer': webgl_data['webgl_unmasked_renderer']
                        }
                    else:
                        raise Exception("WebGL API'den geçersiz format")
                else:
                    raise Exception(f"WebGL API HTTP Error: {response.status}")
            
    except Exception as e:
        raise e

async def create_dolphin_profile(api_token: str, proxy_id=None):
    """Dolphin Anty profili tek tek oluşturur - Yeni API ile + Error logging"""
    
    platform = "windows"
    
    # Random Chrome versiyonu (105-139 arası)
    chrome_version = random.randint(138, 138)
    user_agent = f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_version}.0.0.0 Safari/537.36"
    
    profile_name = f"Profile-{random.randint(100, 999)}"
    
    # WebGL fingerprint al
    try:
        webgl_data = await fetch_random_webgl_fingerprint(api_token, platform)
    except Exception:
        # Hata durumunda varsayılan değerler
        webgl_data = {
            "vendor": "Intel Inc.",
            "renderer": "Intel(R) HD Graphics"
        }
    
    # WebGL2 Maximum - Sabit değer
    webgl2_max_str = json.dumps({
        "MAX_SAMPLES": 8,
        "MAX_DRAW_BUFFERS": 8,
        "MAX_TEXTURE_SIZE": 16384,
        "MAX_ELEMENT_INDEX": 4294967294,
        "MAX_VIEWPORT_DIMS": [16384, 16384],
        "MAX_VERTEX_ATTRIBS": 16,
        "MAX_3D_TEXTURE_SIZE": 2048,
        "MAX_VARYING_VECTORS": 30,
        "MAX_ELEMENTS_INDICES": 2147483647,
        "MAX_TEXTURE_LOD_BIAS": 15,
        "MAX_COLOR_ATTACHMENTS": 8,
        "MAX_ELEMENTS_VERTICES": 2147483647,
        "MAX_RENDERBUFFER_SIZE": 16384,
        "MAX_UNIFORM_BLOCK_SIZE": 65536,
        "MAX_VARYING_COMPONENTS": 120,
        "MAX_TEXTURE_IMAGE_UNITS": 32,
        "MAX_ARRAY_TEXTURE_LAYERS": 2048,
        "MAX_PROGRAM_TEXEL_OFFSET": 7,
        "MIN_PROGRAM_TEXEL_OFFSET": -8,
        "MAX_CUBE_MAP_TEXTURE_SIZE": 16384,
        "MAX_VERTEX_UNIFORM_BLOCKS": 13,
        "MAX_VERTEX_UNIFORM_VECTORS": 4096,
        "MAX_COMBINED_UNIFORM_BLOCKS": 60,
        "MAX_FRAGMENT_UNIFORM_BLOCKS": 13,
        "MAX_UNIFORM_BUFFER_BINDINGS": 72,
        "MAX_FRAGMENT_UNIFORM_VECTORS": 4096,
        "MAX_VERTEX_OUTPUT_COMPONENTS": 124,
        "MAX_FRAGMENT_INPUT_COMPONENTS": 124,
        "MAX_VERTEX_UNIFORM_COMPONENTS": 16384,
        "MAX_VERTEX_TEXTURE_IMAGE_UNITS": 32,
        "MAX_FRAGMENT_UNIFORM_COMPONENTS": 16384,
        "UNIFORM_BUFFER_OFFSET_ALIGNMENT": 256,
        "MAX_COMBINED_TEXTURE_IMAGE_UNITS": 64,
        "MAX_COMBINED_VERTEX_UNIFORM_COMPONENTS": 229376,
        "MAX_TRANSFORM_FEEDBACK_SEPARATE_ATTRIBS": 4,
        "MAX_COMBINED_FRAGMENT_UNIFORM_COMPONENTS": 229376,
        "MAX_TRANSFORM_FEEDBACK_SEPARATE_COMPONENTS": 4,
        "MAX_TRANSFORM_FEEDBACK_INTERLEAVED_COMPONENTS": 128
    })
    
    # Random device name oluştur
    device_names = [
        "DESKTOP-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=7)),
        "PC-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=8)),
        "WIN-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=9)),
        "LAPTOP-" + ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    ]
    random_device_name = random.choice(device_names)
    
    # Random MAC address (daha realistic)
    mac_prefixes = ["00:1B:44", "00:23:AE", "00:26:B9", "00:50:56", "08:00:27", "0C:29:6E"]
    mac_prefix = random.choice(mac_prefixes)
    mac_suffix = f"{random.randint(0,255):02x}:{random.randint(0,255):02x}:{random.randint(0,255):02x}"
    random_mac = f"{mac_prefix}:{mac_suffix}"
    
    # Media devices random sayıları (1-3 arası)
    audio_inputs_count = random.randint(1, 3)
    audio_outputs_count = random.randint(1, 3)
    video_inputs_count = random.randint(1, 3)
    
    # JSON Payload oluştur
    payload = {
        "name": profile_name,
        "tags": ["profile"],
        "platform": platform,
        "platformVersion": "10.0.0",
        "mainWebsite": "google",
        "browserType": "anty",
        "useragent": {
            "mode": "manual",
            "value": user_agent
        },
        "webrtc": {
            "mode": "udpDisabled",
            "ipAddress": ""
        },
        "canvas": {
            "mode": "real"
        },
        "webgl": {
            "mode": "noise"
        },
        "webglInfo": {
            "mode": "manual",
            "vendor": webgl_data["vendor"],
            "renderer": webgl_data["renderer"],
            "webgl2Maximum": webgl2_max_str
        },
        "timezone": {
            "mode": "auto"
        },
        "locale": {
            "mode": "auto"
        },
        "geolocation": {
            "mode": "auto"
        },
        "cpu": {
            "mode": "manual",
            "value": random.choice([4, 6, 8, 12, 16])
        },
        "memory": {
            "mode": "manual",
            "value": random.choice([4, 8, 16])
        },
        "screen": {
            "mode": "manual",
            "resolution": random.choice(["1920x1080", "2560x1440", "1366x768"])
        },
        "doNotTrack": random.choice([0, 1]),
        "macAddress": {
            "mode": "manual",
            "value": random_mac
        },
        "deviceName": {
            "mode": "manual",
            "value": random_device_name
        },
        "audio": {
            "mode": "noise"
        },
        "mediaDevices": {
            "mode": "manual",
            "audioInputs": audio_inputs_count,
            "videoInputs": video_inputs_count,
            "audioOutputs": audio_outputs_count
        },
        "notes": {
            "icon": "",
            "color": "blue",
            "style": "text",
            "content": ""
        },
        "statusId": 0
    }
    
    # Proxy ID varsa ekle
    if proxy_id:
        payload["proxy"] = {"id": proxy_id}
    
    url = "https://dolphin-anty-api.com/browser_profiles"
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        # JSON format için requests.post ile json parametresi kullan
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response_text = response.text
        
        if response.status_code == 200:
            try:
                result = response.json()
            except Exception as json_error:
                technical_details = {
                    "SEBEP": "JSON Parse hatası (profil response)",
                    "HTTP_CODE": response.status_code,
                    "RESPONSE_TEXT": response_text[:500],
                    "JSON_ERROR": str(json_error),
                    "REQUEST_URL": url,
                    "REQUEST_PAYLOAD": str(payload)[:1000],
                    "REQUEST_HEADERS": str(headers),
                    "PROFILE_NAME": profile_name,
                    "PROXY_ID": proxy_id
                }
                log_error_to_file("PROFIL_OLUSTURMA_HATASI", "Profil response JSON parse hatası", technical_details=technical_details)
                return None
            
            # Response formatını kontrol et
            if isinstance(result, dict):
                # Success varsa ve data içinde id varsa
                if result.get('success') and 'data' in result:
                    profile_data = result['data']
                    if isinstance(profile_data, dict) and 'id' in profile_data:
                        profile_id = profile_data['id']
                        return profile_id
                # Direkt id varsa
                elif 'id' in result:
                    profile_id = result['id']
                    return profile_id
                # browserProfileId varsa
                elif 'browserProfileId' in result:
                    profile_id = result['browserProfileId']
                    return profile_id
            
            technical_details = {
                "SEBEP": "API response formatı beklenmeyen",
                "HTTP_CODE": response.status_code,
                "RESPONSE_JSON": str(result),
                "REQUEST_URL": url,
                "REQUEST_PAYLOAD": str(payload)[:1000],
                "REQUEST_HEADERS": str(headers),
                "PROFILE_NAME": profile_name,
                "PROXY_ID": proxy_id
            }
            log_error_to_file("PROFIL_OLUSTURMA_HATASI", "Profil oluşturma - beklenmeyen response", technical_details=technical_details)
            return None
        else:
            technical_details = {
                "SEBEP": f"HTTP {response.status_code} hatası",
                "HTTP_CODE": response.status_code,
                "RESPONSE_TEXT": response_text[:500],
                "REQUEST_URL": url,
                "REQUEST_PAYLOAD": str(payload)[:1000],
                "REQUEST_HEADERS": str(headers),
                "PROFILE_NAME": profile_name,
                "PROXY_ID": proxy_id
            }
            
            try:
                error_response = response.json()
                technical_details["API_ERROR_JSON"] = str(error_response)
            except:
                pass
            
            log_error_to_file("PROFIL_OLUSTURMA_HATASI", f"Profil oluşturma HTTP hatası: {response.status_code}", technical_details=technical_details)
            return None
            
    except Exception as e:
        technical_details = {
            "SEBEP": "Profil oluşturma genel hatası",
            "ERROR": str(e),
            "ERROR_TYPE": str(type(e)),
            "REQUEST_URL": url,
            "REQUEST_PAYLOAD": str(payload)[:1000],
            "REQUEST_HEADERS": str(headers),
            "PROFILE_NAME": profile_name,
            "PROXY_ID": proxy_id
        }
        log_error_to_file("PROFIL_OLUSTURMA_HATASI", f"Profil oluşturma hatası: {e}", technical_details=technical_details)
        return None

async def start_dolphin_profile(profile_id: str, api_token: str, headless: bool = True):
    """Dolphin profili başlatır ve automation port'u döner - Headless desteği ile + Error logging"""
    
    try:
        timeout = aiohttp.ClientTimeout(total=60)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            # Login isteği
            login_url = 'http://localhost:3001/v1.0/auth/login-with-token'
            login_payload = {'token': api_token}
            
            async with session.post(
                login_url,
                json=login_payload,
                headers={'Content-Type': 'application/json'}
            ) as login_response:
                
                login_response_text = await login_response.text()
                
                if login_response.status == 200:
                    # Headless parametresi ekle
                    headless_param = "&headless=1" if headless else ""
                    start_url = f'http://localhost:3001/v1.0/browser_profiles/{profile_id}/start?automation=1{headless_param}'
                    
                    async with session.get(start_url) as start_response:
                        
                        start_response_text = await start_response.text()
                        
                        if start_response.status == 200:
                            try:
                                result = await start_response.json()
                            except Exception as json_error:
                                technical_details = {
                                    "SEBEP": "JSON Parse hatası (start response)",
                                    "PROFILE_ID": profile_id,
                                    "HTTP_CODE": start_response.status,
                                    "RESPONSE_TEXT": start_response_text[:500],
                                    "JSON_ERROR": str(json_error),
                                    "START_URL": start_url
                                }
                                log_error_to_file("PROFIL_BASLATMA_HATASI", "Start response JSON parse hatası", technical_details=technical_details)
                                print_error(f"Start response JSON parse hatası: {json_error}")
                                return None
                            
                            if result.get('success'):
                                if 'automation' in result and 'port' in result['automation']:
                                    port = result['automation']['port']
                                    return port
                                else:
                                    technical_details = {
                                        "SEBEP": "Automation port bulunamadı",
                                        "PROFILE_ID": profile_id,
                                        "HTTP_CODE": start_response.status,
                                        "RESPONSE_JSON": str(result),
                                        "START_URL": start_url
                                    }
                                    log_error_to_file("PROFIL_BASLATMA_HATASI", "Automation port bulunamadı", technical_details=technical_details)
                                    print_error(f"Automation port bulunamadı: {result}")
                                    return None
                            else:
                                technical_details = {
                                    "SEBEP": "API success=false döndü",
                                    "PROFILE_ID": profile_id,
                                    "HTTP_CODE": start_response.status,
                                    "RESPONSE_JSON": str(result),
                                    "START_URL": start_url,
                                    "API_ERROR": result.get('error', 'Bilinmiyor')
                                }
                                log_error_to_file("PROFIL_BASLATMA_HATASI", f"Profil başlatma başarısız: {result}", technical_details=technical_details)
                                print_error(f"Profil başlatma başarısız: {result}")
                                return None
                        else:
                            technical_details = {
                                "SEBEP": f"Start request HTTP {start_response.status}",
                                "PROFILE_ID": profile_id,
                                "HTTP_CODE": start_response.status,
                                "RESPONSE_TEXT": start_response_text[:500],
                                "START_URL": start_url,
                                "REQUEST_HEADERS": dict(session._default_headers)
                            }
                            log_error_to_file("PROFIL_BASLATMA_HATASI", f"Profil başlatma HTTP hatası: {start_response.status}", technical_details=technical_details)
                            print_error(f"Profil başlatma HTTP hatası: {start_response.status}")
                            return None
                else:
                    technical_details = {
                        "SEBEP": f"Login request HTTP {login_response.status}",
                        "PROFILE_ID": profile_id,
                        "HTTP_CODE": login_response.status,
                        "RESPONSE_TEXT": login_response_text[:500],
                        "LOGIN_URL": login_url,
                        "TOKEN_LENGTH": len(api_token) if api_token else 0
                    }
                    log_error_to_file("PROFIL_BASLATMA_HATASI", f"Login başarısız: {login_response.status}", technical_details=technical_details)
                    print_error(f"Login başarısız: {login_response.status}")
                    return None
            
    except asyncio.TimeoutError:
        technical_details = {
            "SEBEP": "Asyncio Timeout (30 saniye)",
            "PROFILE_ID": profile_id,
            "TIMEOUT_DURATION": "30 saniye",
            "LOGIN_URL": 'http://localhost:3001/v1.0/auth/login-with-token',
            "HEADLESS_MODE": headless
        }
        log_error_to_file("PROFIL_BASLATMA_HATASI", "Profil başlatma timeout", technical_details=technical_details)
        print_error("Profil başlatma timeout")
        return None
    except aiohttp.ClientError as e:
        technical_details = {
            "SEBEP": "aiohttp Client hatası",
            "PROFILE_ID": profile_id,
            "CLIENT_ERROR": str(e),
            "ERROR_TYPE": str(type(e)),
            "LOGIN_URL": 'http://localhost:3001/v1.0/auth/login-with-token'
        }
        log_error_to_file("PROFIL_BASLATMA_HATASI", f"aiohttp client hatası: {e}", technical_details=technical_details)
        print_error(f"Profil başlatma client hatası: {e}")
        return None
    except Exception as e:
        technical_details = {
            "SEBEP": "Profil başlatma genel hatası",
            "PROFILE_ID": profile_id,
            "ERROR": str(e),
            "ERROR_TYPE": str(type(e)),
            "HEADLESS_MODE": headless
        }
        log_error_to_file("PROFIL_BASLATMA_HATASI", f"Profil başlatma hatası: {e}", technical_details=technical_details)
        print_error(f"Profil başlatma hatası: {e}")
        return None

async def delete_dolphin_profile(profile_id: str, api_token: str):
    """Dolphin profili siler"""
    
    url = f"https://dolphin-anty-api.com/browser_profiles/{profile_id}?forceDelete=1"
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.delete(url, headers=headers) as response:
                if response.status == 200:
                    return True
                else:
                    return False
    except Exception:
        return False

async def delete_single_profile_async(api_token: str, profile_id: str):
    """Tek profili async olarak siler - Gelişmiş error handling ile"""
    try:
        # Profil ID kontrolü
        if not profile_id or profile_id == "None" or not str(profile_id).strip():
            print_error(f"Geçersiz profil ID: {profile_id}")
            return False
            
        delete_headers = {
            'Authorization': f'Bearer {api_token}',
            'Content-Type': 'application/json'
        }
        
        single_delete_url = f"https://dolphin-anty-api.com/browser_profiles/{profile_id}?forceDelete=1"
        
        # asyncio.to_thread ile sync requests'i async yapar
        response = await asyncio.to_thread(
            requests.delete, 
            single_delete_url, 
            headers=delete_headers, 
            timeout=15
        )
        
        if response.status_code == 200:
            try:
                result = response.json()
                if result.get('success', True):  # Bazı API'larda success field olmayabilir
                    return True
                else:
                    print_error(f"Profil {profile_id} silinemedi: {result.get('error', 'Bilinmeyen hata')}")
                    return False
            except json.JSONDecodeError:
                # JSON olmayan yanıt ama 200 OK ise başarılı kabul et
                return True
        elif response.status_code == 404:
            # Profil zaten yok, başarılı kabul et
            print_info(f"Profil {profile_id} zaten silinmiş (404)")
            return True
        elif response.status_code == 422:
            print_error(f"Profil {profile_id} silinemedi - 422 Unprocessable Entity")
            return False
        else:
            print_error(f"Profil {profile_id} silme HTTP hatası: {response.status_code} - {response.text[:200]}")
            return False
            
    except requests.exceptions.Timeout:
        print_error(f"Profil {profile_id} silme timeout (15 saniye)")
        return False
    except requests.exceptions.ConnectionError as e:
        print_error(f"Profil {profile_id} silme bağlantı hatası: {e}")
        return False
    except Exception as e:
        print_error(f"Profil {profile_id} silme genel hatası: {e}")
        return False

async def cleanup_specific_profiles(api_token: str, profile_ids):
    """Belirtilen profil ID'lerini eş zamanlı siler - Gelişmiş error handling ile"""
    
    if not profile_ids or len(profile_ids) == 0:
        print_info("Silinecek profil yok")
        return True
    
    # Geçersiz ID'leri filtrele
    valid_profile_ids = []
    for profile_id in profile_ids:
        if profile_id and profile_id != "None" and str(profile_id).strip():
            valid_profile_ids.append(str(profile_id).strip())
        else:
            print_warning(f"Geçersiz profil ID atlandı: {profile_id}")
    
    if not valid_profile_ids:
        print_warning("Geçerli profil ID bulunamadı")
        return True
    
    try:
        print_info(f"{len(valid_profile_ids)} profil eş zamanlı siliniyor...")
        
        # Her profil ID'yi logla
        for i, profile_id in enumerate(valid_profile_ids):
            print_info(f"  {i+1}. Profil ID: {profile_id}")
        
        # Tüm silme işlemlerini paralel olarak başlat
        tasks = []
        for profile_id in valid_profile_ids:
            task = asyncio.create_task(delete_single_profile_async(api_token, profile_id))
            tasks.append(task)
        
        # Tüm silme işlemlerini eş zamanlı bekle
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Sonuçları detaylı analiz et
        deleted_count = 0
        error_count = 0
        exception_count = 0
        
        for i, (profile_id, result) in enumerate(zip(valid_profile_ids, results)):
            if isinstance(result, Exception):
                exception_count += 1
                print_error(f"Profil {profile_id} silme exception: {result}")
            elif result is True:
                deleted_count += 1
                print_info(f"✅ Profil {profile_id} başarıyla silindi")
            elif result is False:
                error_count += 1
                print_error(f"❌ Profil {profile_id} silinemedi")
        
        # Özet rapor
        print_info(f"📊 Profil silme özeti:")
        print_info(f"   ✅ Başarılı: {deleted_count}")
        print_info(f"   ❌ Başarısız: {error_count}")
        print_info(f"   🔥 Exception: {exception_count}")
        print_info(f"   📊 Toplam: {len(valid_profile_ids)}")
        
        if deleted_count > 0:
            success_rate = round((deleted_count / len(valid_profile_ids)) * 100, 1)
            print_success(f"✅ {deleted_count}/{len(valid_profile_ids)} profil silindi! (%{success_rate} başarı)")
        else:
            print_warning("⚠️ Hiç profil silinemedi")
        
        # Az çok başarı varsa True döndür
        return deleted_count > 0 or len(valid_profile_ids) == 0
            
    except Exception as e:
        print_error(f"Eş zamanlı profil silme genel hatası: {e}")
        return False

async def cleanup_all_profiles_bulk(api_token: str):
    """Tüm mevcut profilleri toplu olarak siler - Basit ve hızlı"""
    
    try:
        # Önce profil listesini al
        list_url = "https://dolphin-anty-api.com/browser_profiles"
        headers = {
            'Authorization': f'Bearer {api_token}',
            'Content-Type': 'application/json'
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(list_url, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    
                    profiles = None
                    if isinstance(result, list):
                        profiles = result
                    elif result.get('success') and 'data' in result:
                        profiles = result['data']
                    elif 'data' in result:
                        profiles = result['data']
                    
                    if profiles and len(profiles) > 0:
                        # Profil ID'lerini topla
                        profile_ids = []
                        for profile in profiles:
                            profile_id = profile.get('id')
                            if profile_id:
                                profile_ids.append(profile_id)
                        
                        if profile_ids:
                            print_info(f"{len(profile_ids)} profil toplu olarak siliniyor...")
                            
                            # Basit toplu silme - requests ile
                            delete_url = "https://dolphin-anty-api.com/browser_profiles?forceDelete=1"
                            
                            # Payload oluştur
                            payload_parts = []
                            for profile_id in profile_ids:
                                payload_parts.append(f"ids%5B%5D={profile_id}")
                            payload = "&".join(payload_parts)
                            
                            delete_headers = {
                                'Authorization': f'Bearer {api_token}'
                            }
                            
                            # Requests ile toplu silme
                            try:
                                response = requests.delete(delete_url, headers=delete_headers, data=payload, timeout=30)
                                if response.status_code == 200:
                                    print_success(f"✅ {len(profile_ids)} profil başarıyla silindi!")
                                    return True
                                elif response.status_code == 422:
                                    print_warning(f"HTTP 422 - Bazı profiller silinemedi, tek tek silme deneniyor...")
                                    # Tek tek silme dene
                                    deleted_count = 0
                                    for profile_id in profile_ids:
                                        try:
                                            single_delete_url = f"https://dolphin-anty-api.com/browser_profiles/{profile_id}?forceDelete=1"
                                            single_response = requests.delete(single_delete_url, headers=delete_headers, timeout=10)
                                            if single_response.status_code == 200:
                                                deleted_count += 1
                                        except Exception:
                                            continue
                                    
                                    if deleted_count > 0:
                                        print_success(f"✅ {deleted_count}/{len(profile_ids)} profil tek tek silindi!")
                                    return True
                                else:
                                    print_error(f"Toplu silme başarısız: HTTP {response.status_code}")
                                    return False
                            except Exception as e:
                                print_error(f"Toplu silme hatası: {e}")
                                return False
                        else:
                            print_info("Silinecek profil bulunamadı")
                            return True
                    else:
                        print_info("Profil listesi boş")
                        return True
                else:
                    print_error(f"Profil listesi alınamadı: HTTP {response.status}")
                    return False
                    
    except Exception as e:
        print_error(f"Toplu profil temizleme hatası: {e}")
        return False

def cleanup_browser_profiles_folder():
    """Browser profiles klasöründeki tüm klasörleri siler"""
    
    try:
        profiles_path = CONFIG['paths']['browser_profiles']
        
        if not os.path.exists(profiles_path):
            return True
        
        items = os.listdir(profiles_path)
        
        if not items:
            return True
        
        deleted_count = 0
        for item in items:
            item_path = os.path.join(profiles_path, item)
            
            try:
                if os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                    deleted_count += 1
                elif os.path.isfile(item_path):
                    os.remove(item_path)
                    deleted_count += 1
                    
            except Exception:
                pass
        
        return True
        
    except Exception as e:
        print_error(f"Browser profiles temizleme hatası: {e}")
        return False

def cleanup_dolphin_logs():
    """Dolphin Anty logs klasöründeki tüm dosyaları siler"""
    
    try:
        logs_path = CONFIG['paths']['dolphin_logs']
        
        if not os.path.exists(logs_path):
            return True
        
        items = os.listdir(logs_path)
        
        if not items:
            return True
        
        deleted_count = 0
        for item in items:
            item_path = os.path.join(logs_path, item)
            
            try:
                if os.path.isfile(item_path):
                    os.remove(item_path)
                    deleted_count += 1
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                    deleted_count += 1
                    
            except Exception:
                pass
        
        return True
        
    except Exception as e:
        print_error(f"Dolphin logs temizleme hatası: {e}")
        return False

def force_close_browser():
    """Tarayıcıyı psutil ile zorla kapatır"""
    
    try:
        print(f"🔥 Tarayıcı zorla kapatılıyor...")
        
        closed_count = 0
        process_names = ["anty.exe"]
        
        for process_name in process_names:
            try:
                for proc in psutil.process_iter(['pid', 'name']):
                    if proc.info['name'] == process_name:
                        proc.kill()
                        closed_count += 1
                        print(f"✅ {process_name} kapatıldı. PID: {proc.info['pid']}")
                        
            except Exception as e:
                print(f"⚠️ {process_name} kapatma hatası: {e}")
        
        if closed_count > 0:
            print(f"✅ Toplam {closed_count} süreç kapatıldı")
        else:
            print(f"ℹ️ Kapatılacak süreç bulunamadı")
        
        print(f"✅ Tarayıcı kapatma tamamlandı")
        
    except Exception as e:
        print(f"❌ Tarayıcı kapatma hatası: {e}")

def force_kill_anty_browsers():
    """Taskkill ile Anty ve Chrome süreçlerini tamamen kapatır - Gerçek kontrol ile"""
    
    try:
        print_info("🔥 Tüm browser süreçleri zorla kapatılıyor...")
        
        # Önce hangi anty.exe süreçlerin çalıştığını kontrol et (tam eşleşme)
        running_processes = []
        for proc in psutil.process_iter(['pid', 'name']):
            proc_name = proc.info['name'].lower()
            if proc_name == 'anty.exe':
                running_processes.append((proc.info['pid'], proc.info['name']))
        
        if not running_processes:
            print_info("Kapatılacak anty.exe süreci bulunamadı")
            return True
        
        print_info(f"Bulunan anty.exe süreçleri: {len(running_processes)} adet")
        
        # Sadece anty.exe süreçlerini kapat
        result = subprocess.run(['taskkill', '/F', '/IM', 'anty.exe'], 
                              capture_output=True, text=True, timeout=15)
        if result.returncode == 0:
            print_success("✅ Anty.exe süreçleri kapatıldı")
        else:
            print_warning("⚠️ Anty.exe bulunamadı veya kapatılamadı")
        
        # Psutil ile kalan anty.exe süreçlerini zorla kapat (tam eşleşme)
        time.sleep(2)
        remaining_count = 0
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                proc_name = proc.info['name'].lower()
                if proc_name == 'anty.exe':
                    proc.kill()
                    print_info(f"  ✅ Zorla kapatıldı: {proc.info['name']} (PID: {proc.info['pid']})")
                    remaining_count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        # Son kontrol (sadece anty.exe - tam eşleşme)
        time.sleep(1)
        final_check = []
        for proc in psutil.process_iter(['pid', 'name']):
            proc_name = proc.info['name'].lower()
            if proc_name == 'anty.exe':
                final_check.append((proc.info['pid'], proc.info['name']))
        
        if final_check:
            print_warning(f"⚠️ Hala çalışan anty.exe süreçleri var: {len(final_check)} adet")
            for pid, name in final_check:
                print_warning(f"  - {name} (PID: {pid})")
            return False
        else:
            print_success(f"✅ Tüm anty.exe süreçleri başarıyla kapatıldı! ({len(running_processes)} süreç)")
            return True
        
    except Exception as e:
        print_error(f"Taskkill hatası: {e}")
        return False

async def check_dolphin_status():
    """Dolphin Anty'nin çalışıp çalışmadığını kontrol eder"""
    
    try:
        timeout = aiohttp.ClientTimeout(total=5)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get('http://localhost:3001/v1.0/browser_profiles') as response:
                if response.status in [200, 401]:  # 401 = auth gerekli ama servis çalışıyor
                    print_success("Dolphin Anty çalışıyor")
                    return True
                else:
                    print_error(f"Dolphin Anty HTTP hatası: {response.status}")
                    return False
    except Exception as e:
        print_error(f"Dolphin Anty bağlantı hatası: {e}")
        return False

async def determine_page_type_fast(page):
    """Hızlı URL + DOM kontrolü ile sayfa tipini belirler - Bekleme süresi yok"""
    
    try:
        # 1. URL kontrolü (en hızlı)
        current_url = page.url.lower()
        
        # SMS/Telefon onayı URL kontrolleri
        if "startmtsmsidv" in current_url or "mophoneverification" in current_url:
            return "sms_verification"
        
        # Error URL kontrolü
        if "error" in current_url:
            return "error"
        
        # 2. Hızlı DOM element kontrolleri
        # Recovery email input var mı?
        recovery_email_count = await page.locator('input[id="recoveryEmailId"]').count()
        if recovery_email_count > 0:
            return "recovery_email"
        
        # Gmail başarı sayfası elementleri
        success_elements = [
            '[data-email]',
            ':has-text("Hesabınız oluşturuldu")',
            ':has-text("Account created")'
        ]
        
        for selector in success_elements:
            try:
                count = await page.locator(selector).count()
                if count > 0:
                    return "success"
            except:
                continue
        
        # 3. DOM içeriği kontrolü (hızlı metin arama)
        try:
            page_content = await page.content()
            content_lower = page_content.lower()
            
            # Recovery email göstergeleri
            recovery_indicators = ["recoveryemailid", "kurtarma", "recovery", "e-posta adresi", "backup email"]
            recovery_score = sum(1 for indicator in recovery_indicators if indicator in content_lower)
            
            # SMS göstergeleri  
            sms_indicators = ["sms", "telefon", "phone", "verification", "doğrulama", "kod girin", "verify", "mobile"]
            sms_score = sum(1 for indicator in sms_indicators if indicator in content_lower)
            
            # Skorlara göre karar ver
            if recovery_score >= 2:
                return "recovery_email"
            elif sms_score >= 2:
                return "sms_verification"
                
        except:
            pass
        
        # 4. Son element kontrolleri
        # SMS verification sayfası elementleri
        sms_selectors = [
            'input[type="tel"]',
            'input[placeholder*="phone"]',
            'input[placeholder*="telefon"]',
            ':has-text("Telefon numarası")',
            ':has-text("Phone number")'
        ]
        
        for selector in sms_selectors:
            try:
                count = await page.locator(selector).count()
                if count > 0:
                    return "sms_verification"
            except:
                continue
        
        return "unknown"
        
    except Exception:
        return "unknown"

async def human_like_navigation(page):
    """İnsan benzeri navigasyon - TAB tuşları ile"""
    
    # Arduino seçiliyse 2 TAB, değilse 9 TAB
    tab_count = 2 if USE_ARDUINO else 9
    
    # Arduino seçiliyse önce tarayıcıya focus yap
    if USE_ARDUINO:
        activate_browser_window()
        time.sleep(0.5)  # Focus işleminin tamamlanması için bekle
    
    for i in range(tab_count):
        if USE_ARDUINO:
            if arduino_press_key('TAB'):
                time.sleep(random.uniform(0.1, 0.3))
            else:
                # Arduino başarısız olursa Playwright fallback
                await page.keyboard.press('Tab')
                await page.wait_for_timeout(random.randint(100, 300))
        else:
            await page.keyboard.press('Tab')
            await page.wait_for_timeout(random.randint(100, 300))

async def setup_profile_parallel(account_data, api_token, headless=True):
    """Profil kurulum işlemlerini paralel yapar - Proxy desteği ile"""
    
    # Rastgele proxy al
    proxy_data = get_random_proxy()
    if not proxy_data:
        return None, "Proxy bulunamadı"
    
    # Proxy oluştur
    proxy_id = await create_proxy_in_dolphin(api_token, proxy_data)
    if not proxy_id:
        return None, "Proxy oluşturulamadı"
    
    # Profil oluşturma ve cookie validation'ı paralel yap
    profile_task = create_dolphin_profile(api_token, proxy_id)
    cookie_validation = validate_cookie_data_in_database(account_data)
    
    # Profil oluşturma sonucunu bekle
    profile_id = await profile_task
    
    if not profile_id:
        # Proxy'yi temizle
        await delete_proxy_from_dolphin(api_token, proxy_id)
        return None, "Profil oluşturulamadı"
    
    if not cookie_validation:
        # Proxy'yi temizle
        await delete_proxy_from_dolphin(api_token, proxy_id)
        return None, "Cookie verisi geçersiz"
    
    # Cookie import ve profil başlatmayı paralel yap
    cookie_task = asyncio.create_task(
        asyncio.to_thread(import_cookie_to_profile, profile_id, account_data['cookie'])
    )
    
    # Cookie import'u bekle
    cookie_imported = await cookie_task
    if not cookie_imported:
        # Proxy'yi temizle
        await delete_proxy_from_dolphin(api_token, proxy_id)
        return None, "Cookie import başarısız"
    
    # Profil başlatma (headless parametresi ile)
    port = await start_dolphin_profile(profile_id, api_token, headless=headless)
    if not port:
        # Proxy'yi temizle
        await delete_proxy_from_dolphin(api_token, proxy_id)
        return None, "Profil başlatılamadı"
    
    return (profile_id, port, proxy_id), None


async def click_next_button(page, step_name: str):
    """Sonraki butonunu bulup tıklar"""
    
    next_selectors = [
        'button:has-text("Sonraki")',
        'button:has-text("Next")',
        'button[type="submit"]',
        'input[type="submit"]'
    ]
    
    next_clicked = False
    for selector in next_selectors:
        try:
            if await page.locator(selector).count() > 0:
                await page.locator(selector).first.click()
                await page.wait_for_timeout(random.randint(1000, 2000))
                next_clicked = True
                break
        except Exception:
            continue
    
    if not next_clicked:
        print_error(f"{step_name} - Sonraki butonu bulunamadı")
    
    return next_clicked

async def process_single_gmail_account(account_data, profile_id, proxy_id, api_token, thread_num):
    """Tek Gmail hesap işleme fonksiyonu - Hazır profil ile"""
    global total_attempts, successful_accounts, verification_count
    global timeout_errors, profile_errors, cookie_errors, other_errors, HEADLESS_MODE, USE_ARDUINO
    
    start_time = time.time()
    
    try:
        # Cookie import
        cookie_imported = import_cookie_to_profile(profile_id, account_data['cookie'])
        if not cookie_imported:
            error_msg = f"Thread {thread_num}: Cookie import başarısız"
            print_error(error_msg)
            log_error_to_file("COOKIE_IMPORT_HATASI", error_msg, thread_num=thread_num, account_data=account_data)
            if proxy_id:
                await delete_proxy_from_dolphin(api_token, proxy_id)
            # Hesap zaten silindiği için release_account gerekmez
            return False
        
        # Profil başlatma
        port = await start_dolphin_profile(profile_id, api_token, headless=HEADLESS_MODE)
        if not port:
            error_msg = f"Thread {thread_num}: Profil başlatılamadı"
            print_error(error_msg)
            log_error_to_file("PROFIL_BASLATMA_HATASI", error_msg, thread_num=thread_num, account_data=account_data)
            if proxy_id:
                await delete_proxy_from_dolphin(api_token, proxy_id)
            # Hesap zaten silindiği için release_account gerekmez
            return False
        
        # Bu noktadan sonra gerçek hesap açma denemesi başlıyor
        total_attempts += 1
        
        # Browser işlemleri
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp(f"http://localhost:{port}")
            contexts = browser.contexts
            if not contexts:
                print_error(f"Thread {thread_num}: Browser context bulunamadı")
                return False
                
            context = contexts[0]
            pages = context.pages
            
            if not pages:
                page = await context.new_page()
            else:
                page = pages[0]
            
            # Sayfa yükleme - Proxy ve timeout hatalarını yakala
            try:
                await page.goto(account_data['link'], wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_load_state("networkidle", timeout=30000)
            except Exception as e:
                if "net::ERR_TIMED_OUT" in str(e) or "timeout" in str(e).lower():
                    print_warning(f"Thread {thread_num}: Sayfa yükleme timeout, yine de devam ediliyor...")
                    pass
                elif "ERR_PROXY_CONNECTION_FAILED" in str(e):
                    print_warning(f"Thread {thread_num}: Proxy bağlantı hatası, yine de devam ediliyor...")
                    pass
                else:
                    # Diğer hatalar için çık
                    raise e
            
            # Sayfa yüklendikten sonra 1 kez yenile
            await page.wait_for_timeout(500)
            await page.reload(wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=30000)
            await page.wait_for_timeout(1000)
            
            # Arduino seçiliyse hemen pencereyi aktif hale getir
            if USE_ARDUINO:
                activate_browser_window()
                time.sleep(1.0)  # Pencere aktivasyonunun tamamlanması için bekle
            
            # Hata kontrolü - Önce URL'yi kontrol et (TAB'dan önce)
            current_url = page.url.lower()
            if "error" in current_url or "unknownerror" in current_url:
                print_error(f"Thread {thread_num}: Hata sayfası URL tespit edildi: {current_url}")
                return False
            
            # İnsan benzeri navigasyon
            await human_like_navigation(page)
            await page.wait_for_timeout(500)
            
            # Şifre girişi
            random_password = generate_random_password()
            
            # İlk şifre yazma - Arduino veya Playwright
            if USE_ARDUINO:
                # Arduino ile şifre yazma
                for i, char in enumerate(random_password):
                    if arduino_type_char(char):
                        # Arduino başarılı
                        base_delay = random.uniform(0.01, 0.18)
                        
                        if i == 0:
                            base_delay += random.uniform(0.02, 0.15)
                        elif char.isdigit():
                            base_delay += random.uniform(-0.01, 0.12)
                        elif char.isupper():
                            base_delay += random.uniform(0.005, 0.15)
                        
                        momentum = random.choice([-0.05, -0.02, 0, 0.02, 0.05, 0.08])
                        base_delay += momentum
                        base_delay = max(0.005, min(0.4, base_delay))
                        
                        time.sleep(base_delay)
                        
                        if random.random() < 0.08:
                            think_time = random.uniform(0.05, 0.3)
                            time.sleep(think_time)
                        
                        if random.random() < 0.02:
                            forget_time = random.uniform(0.15, 0.6)
                            time.sleep(forget_time)
                    else:
                        # Arduino başarısız, Playwright fallback
                        await page.keyboard.type(char)
                        time.sleep(random.uniform(0.02, 0.2))
            else:
                # Playwright ile şifre yazma
                for i, char in enumerate(random_password):
                    base_delay = random.uniform(0.01, 0.18)
                    
                    if i == 0:
                        base_delay += random.uniform(0.02, 0.15)
                    elif char.isdigit():
                        base_delay += random.uniform(-0.01, 0.12)
                    elif char.isupper():
                        base_delay += random.uniform(0.005, 0.15)
                    elif char in '!@#$%^&*()':
                        base_delay += random.uniform(0.01, 0.18)
                    
                    momentum = random.choice([-0.05, -0.02, 0, 0.02, 0.05, 0.08])
                    base_delay += momentum
                    base_delay = max(0.005, min(0.4, base_delay))
                    
                    await page.keyboard.type(char)
                    await page.wait_for_timeout(int(base_delay * 1000))
                    
                    if random.random() < 0.08:
                        think_time = random.uniform(0.05, 0.3)
                        await page.wait_for_timeout(int(think_time * 1000))
                    
                    if random.random() < 0.02:
                        forget_time = random.uniform(0.15, 0.6)
                        await page.wait_for_timeout(int(forget_time * 1000))
            
            # TAB ile ikinci alana geç - Arduino veya Playwright
            await page.wait_for_timeout(random.randint(200, 400))
            if USE_ARDUINO:
                if not arduino_press_key('TAB'):
                    await page.keyboard.press('Tab')
                time.sleep(random.uniform(0.1, 0.3))
            else:
                await page.keyboard.press('Tab')
                await page.wait_for_timeout(random.randint(100, 300))
            
            # İkinci şifre yazma - Arduino veya Playwright
            if USE_ARDUINO:
                # Arduino ile ikinci şifre yazma (hafızadan)
                for i, char in enumerate(random_password):
                    if arduino_type_char(char):
                        # Arduino başarılı
                        base_delay = random.uniform(0.008, 0.15)
                        
                        if i == 0:
                            base_delay += random.uniform(0.01, 0.12)
                        elif char.isdigit():
                            base_delay += random.uniform(-0.02, 0.10)
                        elif char.isupper():
                            base_delay += random.uniform(0.003, 0.12)
                        
                        memory_momentum = random.choice([-0.04, -0.02, 0, 0.02, 0.04, 0.06])
                        base_delay += memory_momentum
                        
                        if random.random() < 0.05:
                            base_delay += random.uniform(0.05, 0.25)
                        
                        base_delay = max(0.003, min(0.35, base_delay))
                        
                        time.sleep(base_delay)
                        
                        if random.random() < 0.04:
                            think_time = random.uniform(0.03, 0.2)
                            time.sleep(think_time)
                        
                        if random.random() < 0.01:
                            remember_time = random.uniform(0.1, 0.4)
                            time.sleep(remember_time)
                    else:
                        # Arduino başarısız, Playwright fallback
                        await page.keyboard.type(char)
                        time.sleep(random.uniform(0.01, 0.15))
            else:
                # Playwright ile ikinci şifre yazma
                for i, char in enumerate(random_password):
                    base_delay = random.uniform(0.008, 0.15)
                    
                    if i == 0:
                        base_delay += random.uniform(0.01, 0.12)
                    elif char.isdigit():
                        base_delay += random.uniform(-0.02, 0.10)
                    elif char.isupper():
                        base_delay += random.uniform(0.003, 0.12)
                    elif char in '!@#$%^&*()':
                        base_delay += random.uniform(0.005, 0.13)
                    
                    memory_momentum = random.choice([-0.04, -0.02, 0, 0.02, 0.04, 0.06])
                    base_delay += memory_momentum
                    
                    if random.random() < 0.05:
                        base_delay += random.uniform(0.05, 0.25)
                    
                    base_delay = max(0.003, min(0.35, base_delay))
                    
                    await page.keyboard.type(char)
                    await page.wait_for_timeout(int(base_delay * 1000))
                    
                    if random.random() < 0.04:
                        think_time = random.uniform(0.03, 0.2)
                        await page.wait_for_timeout(int(think_time * 1000))
                    
                    if random.random() < 0.01:
                        remember_time = random.uniform(0.1, 0.4)
                        await page.wait_for_timeout(int(remember_time * 1000))
            
            # Enter bas - Arduino veya Playwright
            await page.wait_for_timeout(random.randint(300, 600))
            if USE_ARDUINO:
                if not arduino_press_key('ENTER'):
                    await page.keyboard.press('Enter')
                time.sleep(random.uniform(0.1, 0.3))
            else:
                await page.keyboard.press('Enter')
            
            # 10 saniye bekle
            await page.wait_for_timeout(8000)
            
            # URL kontrolü - SMS onay tespit
            current_url = page.url.lower()
            if "startmtsmsidv" in current_url or "mophoneverification" in current_url:
                print_error(f"Thread {thread_num}: SMS onayı tespit edildi")
                verification_count += 1
                # Hesap zaten silindiği için release_account gerekmez
                return False
            
            # Recovery email işlemi
            recovery_email_selector = 'input[id="recoveryEmailId"]'
            if await page.locator(recovery_email_selector).count() > 0:
                # Random recovery email
                random_string = ''.join(random.choices(string.ascii_lowercase + string.digits, k=12))
                recovery_email = f"{random_string}@hotmail.com"
                
                # Recovery email'i yaz - Her zaman Playwright ile
                await page.locator(recovery_email_selector).fill(recovery_email)
                await page.wait_for_timeout(random.randint(500, 1000))
                
                # Sonraki butonuna bas
                await click_next_button(page, "Recovery email sonrası")
                
                # Gmail adresini al
                await page.wait_for_timeout(random.randint(4000, 6000))
                
                gmail_address = None
                try:
                    email_element = page.locator('[data-email]').first
                    element_count = await email_element.count()
                    if element_count > 0:
                        gmail_address = await email_element.get_attribute('data-email')
                    else:
                        # Alternatif selectors dene
                        alt_selectors = [
                            '[data-email]',
                            'div[data-email]',
                            'span[data-email]',
                            'input[data-email]'
                        ]
                        
                        for selector in alt_selectors:
                            try:
                                elements = page.locator(selector)
                                count = await elements.count()
                                if count > 0:
                                    gmail_address = await elements.first.get_attribute('data-email')
                                    if gmail_address:
                                        break
                            except Exception:
                                continue
                                
                except Exception as e:
                    print_error(f"Thread {thread_num}: Gmail adresi alma hatası: {e}")
                
                # Gmail adresi bulunamadıysa hata ver
                if not gmail_address:
                    print_error(f"Thread {thread_num}: Gmail adresi bulunamadı")
                    # Hesap zaten silindiği için release_account gerekmez
                    return False
                
                # İkinci sayfa - Sonraki butonuna bas
                await page.wait_for_timeout(random.randint(200, 400))
                await click_next_button(page, "İkinci sayfa")
                
                # Üçüncü sayfa - Kabul ediyorum
                await page.wait_for_timeout(random.randint(1000, 2000))
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(random.randint(1000, 2000))
                
                # "Kabul ediyorum" butonunu ara ve bas
                accept_selectors = [
                    'button:has-text("Kabul ediyorum")',
                    'button:has-text("I agree")',
                    'button:has-text("Accept")',
                    'button:has-text("Agree")',
                    'button[type="submit"]',
                    'input[type="submit"]'
                ]
                
                accept_clicked = False
                for selector in accept_selectors:
                    try:
                        await page.wait_for_timeout(500)
                        if await page.locator(selector).count() > 0:
                            await page.locator(selector).first.click()
                            accept_clicked = True
                            await page.wait_for_timeout(5000)
                            break
                    except Exception:
                        continue
                
                # Hesap açma süresini hesapla
                end_time = time.time()
                total_time = round(end_time - start_time, 2)
                
                # Veritabanına kaydet
                save_success = save_account_to_s20(gmail_address, random_password, recovery_email)
                
                if save_success:
                    successful_accounts += 1
                    delete_account_from_basla(account_data['id'])
                    
                    print_success(f"Thread {thread_num}: Hesap oluşturuldu! | {gmail_address}:{random_password}:{recovery_email} | Süre: {total_time} saniye")
                    
                    return True
                else:
                    print_error(f"Thread {thread_num}: Veritabanına kaydetme başarısız")
            else:
                print_error(f"Thread {thread_num}: SMS onay tespit edildi")
                verification_count += 1
        
        return False
        
    except Exception as e:
        print_error(f"Thread {thread_num}: İşlem hatası: {e}")
        if account_data:
            release_account(account_data['id'])
        return False
    
    except KeyboardInterrupt:
        print_warning("CTRL+C algılandı")
        raise
    finally:
        # Sadece proxy'yi temizle - Profil silme toplu silmede yapılacak
        if proxy_id:
            try:
                await delete_proxy_from_dolphin(api_token, proxy_id)
            except Exception:
                pass

async def process_multiple_accounts(thread_count=6, use_proxy=True):
    """Aynı anda birden fazla hesap işler - Proxy veya Mobil IP seçeneği ile"""
    
    API_TOKEN = CONFIG['dolphin']['api_token']
    
    # 1. Tüm hesapları hazırla
    accounts_data = []
    proxy_data_list = []
    
    for i in range(thread_count):
        # Hesap al
        account_data = get_available_account()
        if not account_data:
            print_error(f"Thread {i+1}: Kullanılabilir hesap bulunamadı")
            continue
            
        # Cookie validate et
        if not validate_cookie_data_in_database(account_data):
            print_error(f"Thread {i+1}: Cookie verisi geçersiz")
            release_account(account_data['id'])
            continue
            
        accounts_data.append(account_data)
        
        if use_proxy:
            # Proxy verisi al (henüz oluşturma)
            proxy_data = get_random_proxy()
            if not proxy_data:
                print_error(f"Thread {i+1}: Proxy bulunamadı")
                release_account(account_data['id'])
                continue
            proxy_data_list.append(proxy_data)
        else:
            proxy_data_list.append(None)
    
    if not accounts_data:
        print_error("Hiç hesap hazırlanamadı")
        return 0, []
    
    if use_proxy:
        # 2. Tüm proxy'leri paralel oluştur
        print_info(f"{len(proxy_data_list)} proxy eş zamanlı oluşturuluyor...")
        proxy_tasks = []
        for i, proxy_data in enumerate(proxy_data_list):
            if proxy_data:
                task = asyncio.create_task(create_proxy_in_dolphin(API_TOKEN, proxy_data))
                proxy_tasks.append(task)
            else:
                proxy_tasks.append(None)
        
        # Tüm proxy oluşturma işlemlerini bekle
        proxy_results = []
        for i, task in enumerate(proxy_tasks):
            if task:
                try:
                    result = await task
                    proxy_results.append(result)
                except Exception as e:
                    print_error(f"Thread {i+1}: Proxy oluşturma hatası: {e}")
                    proxy_results.append(None)
            else:
                proxy_results.append(None)
        
        # Başarılı proxy'leri ve hesapları filtrele
        final_accounts = []
        proxy_ids = []
        
        for i, (account_data, proxy_result) in enumerate(zip(accounts_data, proxy_results)):
            if proxy_result is None:
                print_error(f"Thread {i+1}: Proxy oluşturulamadı")
                release_account(account_data['id'])
                continue
            else:
                final_accounts.append(account_data)
                proxy_ids.append(proxy_result)
        
        if not final_accounts:
            print_error("Hiç proxy oluşturulamadı")
            return 0, []
        
        print_success(f"✅ {len(proxy_ids)} proxy başarıyla oluşturuldu!")
        accounts_data = final_accounts
    else:
        proxy_ids = [None] * len(accounts_data)
    
    # 3. Tüm profilleri paralel oluştur
    print_info(f"{len(accounts_data)} profil eş zamanlı oluşturuluyor...")
    profile_tasks = []
    for i, proxy_id in enumerate(proxy_ids):
        task = asyncio.create_task(create_dolphin_profile(API_TOKEN, proxy_id))
        profile_tasks.append(task)
    
    # Tüm profil oluşturma işlemlerini bekle
    profile_results = await asyncio.gather(*profile_tasks, return_exceptions=True)
    
    # Başarılı profilleri filtrele
    final_data = []
    profile_ids = []
    failed_profiles = 0
    
    for i, (account_data, proxy_id, profile_result) in enumerate(zip(accounts_data, proxy_ids, profile_results)):
        if isinstance(profile_result, Exception):
            failed_profiles += 1
            if proxy_id:
                await delete_proxy_from_dolphin(API_TOKEN, proxy_id)
            release_account(account_data['id'])
            continue
        elif profile_result is None:
            failed_profiles += 1
            if proxy_id:
                await delete_proxy_from_dolphin(API_TOKEN, proxy_id)
            release_account(account_data['id'])
            continue
        else:
            final_data.append((account_data, profile_result, proxy_id))
            profile_ids.append(profile_result)
    
    if not final_data:
        print_error("Hiç profil oluşturulamadı")
        return 0, []
    
    if failed_profiles > 0:
        print_warning(f"⚠️ {failed_profiles} profil oluşturulamadı, {len(profile_ids)} profil başarılı")
    else:
        print_success(f"✅ {len(profile_ids)} profil başarıyla oluşturuldu!")
    
    # 4. Her profil için paralel işlem başlat
    print_info(f"{len(profile_ids)} profil başlatılıp Gmail hesap oluşturma işlemi başlıyor...")
    tasks = []
    for i, (account_data, profile_id, proxy_id) in enumerate(final_data):
        task = asyncio.create_task(
            process_single_gmail_account(account_data, profile_id, proxy_id, API_TOKEN, i+1)
        )
        tasks.append(task)
    
    # Tüm task'ları bekle
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Sonuçları say
    successful_count = 0
    for result in results:
        if result is True:
            successful_count += 1
        elif isinstance(result, Exception):
            print_error(f"Thread hatası: {result}")
    
    return successful_count, profile_ids

async def main():
    """Ana döngü - Proxy veya Mobil IP seçenekli"""
    
    global total_attempts, successful_accounts, HEADLESS_MODE, USE_ARDUINO, MODEM_RESTART_INTERVAL
    
    API_TOKEN = CONFIG['dolphin']['api_token']
    
    print_header("Gmail Hesap Oluşturma Sistemi")
    
    # IP türü seçeneği
    while True:
        connection_choice = input("🌐 IP türünü seçin (e: Proxy | h: Mobil IP | m: Modem IP | mp: Mobil Proxy): ").lower()
        if connection_choice in ['e', 'evet', 'yes', 'y']:
            IP_TYPE = "proxy"
            print_success("✅ Proxy sistemi seçildi")
            break
        elif connection_choice in ['h', 'hayır', 'no', 'n']:
            IP_TYPE = "mobile"
            print_success("✅ Mobil IP sistemi seçildi")
            break
        elif connection_choice in ['m', 'modem']:
            IP_TYPE = "modem"
            print_success("✅ Modem IP sistemi seçildi")
            break
        elif connection_choice in ['mp', 'mobile_proxy', 'mobilproxy']:
            IP_TYPE = "mobile_proxy"
            print_success("✅ Mobil Proxy sistemi seçildi")
            break
        else:
            print_error("❌ Lütfen 'e' (proxy), 'h' (mobil IP), 'm' (modem IP) veya 'mp' (mobil proxy) yazın!")
    
    if IP_TYPE == "proxy":
        # Proxy dosyasını kontrol et
        proxies = load_proxies()
        if not proxies:
            print_error("proxyler.txt dosyası bulunamadı veya boş!")
            print_info("Lütfen proxyler.txt dosyasına ip:port formatında proxy'ler ekleyin.")
            return
        else:
            print_success(f"{len(proxies)} proxy yüklendi!")
    elif IP_TYPE == "mobile":
        # ADB cihaz kontrolü
        target_device = CONFIG['adb']['device_id']
        print_info(f"Mobil cihaz kontrolü: {target_device}")
        
        try:
            # ADB cihaz bağlantısını test et
            test_cmd = ['adb', '-s', target_device, 'shell', 'echo', 'test']
            test_result = subprocess.run(test_cmd, capture_output=True, text=True, timeout=5)
            
            if test_result.returncode == 0:
                print_success(f"✅ ADB cihaz bağlantısı başarılı: {target_device}")
                
                # Root kontrolü
                root_cmd = ['adb', '-s', target_device, 'shell', 'su', '-c', 'id']
                root_result = subprocess.run(root_cmd, capture_output=True, text=True, timeout=5)
                
                if root_result.returncode == 0 and 'uid=0' in root_result.stdout:
                    print_success("✅ Root erişimi başarılı")
                else:
                    print_error("❌ Root erişimi başarısız! Cihazda root gerekli.")
                    return
            else:
                print_error(f"❌ ADB cihaz bağlantısı başarısız: {target_device}")
                print_info("Lütfen cihazın bağlı ve USB debugging açık olduğundan emin olun.")
                return
                
        except Exception as e:
            print_error(f"ADB test hatası: {e}")
            return
    elif IP_TYPE == "modem":
        # Modem ayarları - test yapmadan geç
        print_success("✅ Modem IP sistemi hazır!")
        
        # Modem restart sıklığını sor
        while True:
            try:
                restart_input = input("🌐 Modem kaç turda bir restart edilsin? (1-10): ")
                MODEM_RESTART_INTERVAL = int(restart_input)
                if 1 <= MODEM_RESTART_INTERVAL <= 10:
                    break
                else:
                    print("❌ Lütfen 1-10 arasında bir sayı girin!")
            except ValueError:
                print("❌ Lütfen geçerli bir sayı girin!")
        
        print_success(f"✅ Modem {MODEM_RESTART_INTERVAL} turda bir restart edilecek")
    elif IP_TYPE == "mobile_proxy":
        # Mobil proxy dosyasını kontrol et
        proxies = load_proxies()
        if not proxies:
            print_error("proxyler.txt dosyası bulunamadı veya boş!")
            print_info("Lütfen proxyler.txt dosyasına ip:port:user:pass formatında mobil proxy'ler ekleyin.")
            return
        else:
            print_success(f"✅ {len(proxies)} mobil proxy yüklendi!")
        
        # IP sıfırlama URL kontrolü
        ip_reset_url = CONFIG.get('mobile_proxy', {}).get('ip_reset_url')
        if not ip_reset_url or ip_reset_url == "http://example.com/reset-ip":
            print_error("❌ Mobil proxy IP sıfırlama URL'i config.json'da ayarlanmamış!")
            print_info("Lütfen config.json'da mobile_proxy.ip_reset_url'i gerçek URL ile güncelleyin.")
            return
        else:
            print_success(f"✅ IP sıfırlama URL'i ayarlandı: {ip_reset_url}")
        
        # Mobil proxy restart sıklığını sor
        MOBILE_PROXY_RESTART_INTERVAL = CONFIG.get('mobile_proxy', {}).get('reset_interval', 1)
        print_success(f"✅ Mobil proxy {MOBILE_PROXY_RESTART_INTERVAL} turda bir IP sıfırlanacak")
    
    # Thread sayısını kullanıcıdan al
    while True:
        try:
            thread_input = input("🔢 Kaç thread ile çalışmak istiyorsunuz? (1-30): ")
            THREAD_COUNT = int(thread_input)
            if 1 <= THREAD_COUNT <= 30:
                break
            else:
                print("❌ Lütfen 1-30 arasında bir sayı girin!")
        except ValueError:
            print("❌ Lütfen geçerli bir sayı girin!")
    
    # Otomasyon türü seçeneği
    while True:
        automation_choice = input("🤖 Otomasyon türünü seçin (a: Arduino | p: Playwright): ").lower()
        if automation_choice in ['a', 'arduino']:
            USE_ARDUINO = True
            print_success("✅ Arduino Leonardo sistemi seçildi")
            break
        elif automation_choice in ['p', 'playwright']:
            USE_ARDUINO = False
            print_success("✅ Playwright sistemi seçildi")
            break
        else:
            print_error("❌ Lütfen 'a' (Arduino) veya 'p' (Playwright) yazın!")
    
    # Arduino seçildiyse bağlantı test et
    if USE_ARDUINO:
        print_info("Arduino Leonardo aranıyor ve bağlanıyor...")
        if find_arduino_leonardo():
            print_success("✅ Arduino Leonardo bağlantısı başarılı!")
        else:
            print_warning("❌ Arduino Leonardo bulunamadı! Playwright fallback kullanılacak.")
            USE_ARDUINO = False
    
    # Headless mod seçeneği (sadece Playwright için)
    if not USE_ARDUINO:
        while True:
            headless_input = input("🖥️ Headless modda çalışmak istiyor musunuz? (y/n): ").lower()
            if headless_input in ['y', 'yes', 'e', 'evet']:
                HEADLESS_MODE = True
                break
            elif headless_input in ['n', 'no', 'h', 'hayır']:
                HEADLESS_MODE = False
                break
            else:
                print("❌ Lütfen y/n veya e/h girin!")
    else:
        HEADLESS_MODE = False  # Arduino ile her zaman görünür mod
        print_info("Arduino modunda tarayıcı her zaman görünür olacak")
    
    if IP_TYPE == "proxy":
        print_info(f"Proxy sistemi ile {THREAD_COUNT} thread ile paralel çalışır")
        print_info("Her profil için rastgele proxy kullanılacak")
        print_warning("IP değiştirme sistemi devre dışı - Proxy'ler kullanılıyor")
    elif IP_TYPE == "mobile":
        print_info(f"Mobil IP sistemi ile {THREAD_COUNT} thread ile paralel çalışır")
        print_info("Her döngü başında uçak modu ile IP değiştirilecek")
        print_warning("Proxy sistemi devre dışı - Mobil IP kullanılıyor")
    elif IP_TYPE == "modem":
        print_info(f"Modem IP sistemi ile {THREAD_COUNT} thread ile paralel çalışır")
        print_info("Her döngü başında modem restart ile IP değiştirilecek")
        print_warning("Proxy sistemi devre dışı - Modem IP kullanılıyor")
    
    print_info(f"Headless mod: {'Açık' if HEADLESS_MODE else 'Kapalı'}")
    
    # Veritabanı bağlantısını test et
    print_info("Veritabanı bağlantısı test ediliyor...")
    test_connection = get_database_connection()
    if not test_connection:
        print_error("Veritabanı bağlantısı başarısız! Lütfen bağlantı bilgilerini kontrol edin.")
        return
    else:
        test_connection.close()
        print_success("Veritabanı bağlantısı başarılı!")
    
    print_success(f"{THREAD_COUNT} thread ile sürekli döngü sistemi başlıyor...")
    print_warning("CTRL+C ile durdurmak için...")
    
    cycle_count = 0
    
    try:
        while True:  # Sonsuz döngü
            cycle_count += 1
            
            if IP_TYPE == "proxy":
                connection_type = "PROXY"
            elif IP_TYPE == "mobile":
                connection_type = "MOBİL IP"
            elif IP_TYPE == "modem":
                connection_type = "MODEM IP"
            elif IP_TYPE == "mobile_proxy":
                connection_type = "MOBİL PROXY"
            
            print_header(f"DÖNGÜ {cycle_count} - {THREAD_COUNT} PARALEL THREAD ({connection_type})")
            print_stats()
            
            # IP değiştirme sistemi - Sıklık kontrolü ile
            if IP_TYPE == "mobile":
                print_info("📱 Mobil IP değiştiriliyor...")
                toggle_airplane_mode()
                await asyncio.sleep(5)  # IP değişimini bekle
            elif IP_TYPE == "modem" and cycle_count % MODEM_RESTART_INTERVAL == 0:
                print_info(f"🌐 Modem IP değiştiriliyor... (Döngü {cycle_count}, {MODEM_RESTART_INTERVAL} turda bir)")
                await restart_modem_ip()
            elif IP_TYPE == "modem":
                remaining_cycles = MODEM_RESTART_INTERVAL - (cycle_count % MODEM_RESTART_INTERVAL)
                print_info(f"🌐 Modem restart atlandı (Döngü {cycle_count}, sonraki restart: {remaining_cycles} döngü sonra)")
            elif IP_TYPE == "mobile_proxy" and cycle_count % MOBILE_PROXY_RESTART_INTERVAL == 0:
                print_info(f"📱 Mobil proxy IP sıfırlanıyor... (Döngü {cycle_count}, {MOBILE_PROXY_RESTART_INTERVAL} turda bir)")
                await reset_mobile_proxy_ip()
            elif IP_TYPE == "mobile_proxy":
                remaining_cycles = MOBILE_PROXY_RESTART_INTERVAL - (cycle_count % MOBILE_PROXY_RESTART_INTERVAL)
                print_info(f"📱 Mobil proxy IP sıfırlama atlandı (Döngü {cycle_count}, sonraki sıfırlama: {remaining_cycles} döngü sonra)")
            
            # Temizlik işlemleri (her döngüde)
            print_info("🧹 Klasör temizleme işlemleri...")
            cleanup_browser_profiles_folder()
            cleanup_dolphin_logs()
            
            # Kısa bekleme
            await asyncio.sleep(3)
            
            # Multi-threaded Gmail hesap işlemi
            print_info(f"{THREAD_COUNT} thread başlatılıyor...")
            use_proxy = (IP_TYPE == "proxy" or IP_TYPE == "mobile_proxy")
            successful_count, profile_ids = await process_multiple_accounts(THREAD_COUNT, use_proxy)
            
            # İş bitince hemen tüm tarayıcıları kapat
            print_info("Browser süreçleri kapatılıyor...")
            force_kill_anty_browsers()
            await asyncio.sleep(3)
            
            # Profilleri sil
            print_info("Dolphin profilleri siliniyor...")
            await cleanup_specific_profiles(API_TOKEN, profile_ids)
            
            # Döngü sonucu
            print_success(f"DÖNGÜ {cycle_count} TAMAMLANDI!")
            print_info(f"Bu döngüde {successful_count}/{THREAD_COUNT} hesap başarılı")
            
            # İstatistikleri göster
            print_stats()
        
    except KeyboardInterrupt:
        print_header("SİSTEM DURDURULUYOR")
        print_warning("CTRL+C algılandı - Sistem durduruluyor...")
        print_info("Tüm tarayıcılar manuel inceleme için açık bırakılıyor...")
        print_stats()
        print_success("Sistem güvenli şekilde durduruldu!")
    except Exception as e:
        print_error(f"Sistem hatası: {e}")
        force_close_browser()
        print_warning("Sistem yeniden başlatılıyor...")

if __name__ == '__main__':
    asyncio.run(main())
