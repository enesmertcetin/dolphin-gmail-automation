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
import subprocess
import ctypes
from datetime import datetime
import psutil
import os
import shutil

# Global değişkenler
start_time_global = time.time()
HEADLESS_MODE = False  # Global headless mod değişkeni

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
        'type': 'socks5',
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
                if response.status == 200:
                    result = await response.json()
                    if 'data' in result:
                        proxy_id = result['data']['id']
                        print_success(f"Proxy oluşturuldu: {proxy_data['host']}:{proxy_data['port']} (ID: {proxy_id})")
                        return proxy_id
                    else:
                        print_error(f"Proxy oluşturma başarısız: {result}")
                        return None
                else:
                    print_error(f"Proxy oluşturma HTTP hatası: {response.status}")
                    return None
    except Exception as e:
        print_error(f"Proxy oluşturma hatası: {e}")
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
    """kullanım=0 olan rastgele bir hesap getirir ve kullanım=1 yapar"""
    connection = get_database_connection()
    if not connection:
        return None
    
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM hesaplar WHERE kullanim = 0 ORDER BY id DESC LIMIT 1")
        account = cursor.fetchone()
        
        if account:
            cursor.execute("UPDATE hesaplar SET kullanim = 1 WHERE id = %s", (account['id'],))
            connection.commit()
            return account
        else:
            return None
            
    except Error as e:
        print_error(f"Veritabanı sorgu hatası: {e}")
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
            
            print(f"💾 s20 veritabanına kaydedildi")
            print(f"   📧 Mail: {mail}")
            print(f"   🔑 Parola: {password}")
            print(f"   🔄 Kurtarma: {recovery_email}")
            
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
    """Geliştirilmiş cookie import fonksiyonu - retry mekanizması ile"""
    
    if not cookies_data:
        return False
    
    # Cookie verisini validate et
    try:
        if isinstance(cookies_data, str):
            if not cookies_data.strip():
                return False
            cookies_json = json.loads(cookies_data)
        else:
            cookies_json = cookies_data
            
        if not isinstance(cookies_json, list) or len(cookies_json) == 0:
            return False
        
    except json.JSONDecodeError:
        print_error("Cookie JSON parse hatası")
        return False
    except Exception:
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
    for attempt in range(max_retries):
        try:
            # Profil hazır olması için kısa bekleme
            if attempt > 0:
                time.sleep(random.uniform(2, 5))
            
            response = requests.post(
                url, 
                headers=headers, 
                data=json.dumps(payload),
                timeout=30
            )
            
            if response.status_code == 200:
                return True
                    
            elif response.status_code == 500:
                if attempt == max_retries - 1:
                    print_error(f"HTTP 500 - Cookie import başarısız ({max_retries} deneme)")
                    return False
                continue
                    
            elif response.status_code == 404:
                print_error("Profil bulunamadı")
                return False
                
            elif response.status_code == 400:
                print_error("Geçersiz cookie verisi")
                return False
                
            else:
                if 500 <= response.status_code < 600 and attempt < max_retries - 1:
                    continue
                else:
                    print_error(f"HTTP {response.status_code} - Cookie import hatası")
                    return False
            
        except requests.exceptions.Timeout:
            if attempt == max_retries - 1:
                print_error("Cookie import timeout")
                return False
            continue
                
        except requests.exceptions.ConnectionError:
            if attempt == max_retries - 1:
                print_error("Dolphin Anty bağlantı hatası")
                return False
            time.sleep(3)
            continue
                
        except Exception as e:
            if attempt == max_retries - 1:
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

async def create_dolphin_profiles_bulk(api_token: str, proxy_ids_list, count=1):
    """Dolphin Anty profilleri toplu oluşturur - Eski ayarlarla random"""
    
    platform = "windows"
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    
    # Items listesi oluştur - Her profil için ayrı ayarlar
    items = []
    for i in range(count):
        profile_name = f"Profile-{random.randint(100, 999)}"
        
        # Her profil için WebGL fingerprint al
        try:
            webgl_data = await fetch_random_webgl_fingerprint(api_token, platform)
        except Exception:
            # Hata durumunda varsayılan değerler
            webgl_data = {
                "vendor": "Intel Inc.",
                "renderer": "Intel(R) HD Graphics"
            }
        
        webgl2_max_str = json.dumps({})
        
        item = {
            "name": profile_name,
            "tags": ["profile"],
            "platform": platform,
            "browserType": "anty", 
            "mainWebsite": "google",
            "useragent": {
                "mode": "manual",
                "value": user_agent
            },
            "webrtc": {
                "mode": "altered",
                "ipAddress": None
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
                "mode": "auto",
                "value": None
            },
            "locale": {
                "mode": "auto", 
                "value": None
            },
            "geolocation": {
                "mode": "auto",
                "latitude": None,
                "longitude": None,
                "accuracy": None
            },
            "cpu": {
                "mode": "manual",
                "value": random.choice([4, 6, 8, 12, 16])
            },
            "memory": {
                "mode": "manual",
                "value": random.choice([4, 8, 16, 32])
            },
            "screen": {
                "mode": "manual",
                "resolution": random.choice(["1920x1080", "2560x1440", "1366x768"])
            },
            "audio": {
                "mode": "noise"
            },
            "mediaDevices": {
                "mode": "manual",
                "audioInputs": random.randint(1, 3),
                "videoInputs": random.randint(1, 3),
                "audioOutputs": random.randint(1, 3)
            },
            "ports": {
                "mode": "protect",
                "blacklist": "3389,5900,5800"
            },
            "doNotTrack": random.choice([0, 1]),
            "platformVersion": "10.0.0",
            "connectionSaveData": 0,
            "macAddress": {
                "mode": "manual",
                "value": f"02:{random.randint(10,99):02x}:{random.randint(10,99):02x}:{random.randint(10,99):02x}:{random.randint(10,99):02x}:{random.randint(10,99):02x}"
            },
            "deviceName": {
                "mode": "manual",
                "value": f"DESKTOP-{random.choice(['WIN', 'PC', 'LAB'])}{random.randint(100,999)}"
            },
            "notes": {
                "content": None,
                "color": "blue",
                "style": "text",
                "icon": None
            },
            "statusId": 0
        }
        
        # Proxy ID varsa ekle
        if i < len(proxy_ids_list) and proxy_ids_list[i]:
            item["proxy"] = {"id": proxy_ids_list[i]}
        
        items.append(item)
    
    payload = {
        "items": items
    }
    
    url = "https://dolphin-anty-api.com/browser_profiles/mass"
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload), timeout=60)
        if response.status_code == 200:
            result = response.json()
            # Response formatını kontrol et
            if isinstance(result, dict):
                # Success ve ids array'i varsa
                if result.get('success') and 'ids' in result:
                    profile_ids = result['ids']
                    print_success(f"✅ {len(profile_ids)} profil toplu oluşturuldu!")
                    return profile_ids
                # Dict içinde data varsa
                elif 'data' in result:
                    profile_ids = []
                    for profile_data in result['data']:
                        if isinstance(profile_data, dict) and 'id' in profile_data:
                            profile_ids.append(profile_data['id'])
                    print_success(f"✅ {len(profile_ids)} profil toplu oluşturuldu!")
                    return profile_ids
                elif 'browserProfileId' in result:
                    # Tek profil response'u
                    return [result['browserProfileId']]
            elif isinstance(result, list):
                # Direkt liste dönerse
                profile_ids = []
                for profile_data in result:
                    if isinstance(profile_data, dict) and 'id' in profile_data:
                        profile_ids.append(profile_data['id'])
                print_success(f"✅ {len(profile_ids)} profil toplu oluşturuldu!")
                return profile_ids
            
            print_error(f"Toplu profil oluşturma - beklenmeyen response: {result}")
            return None
        else:
            print_error(f"Toplu profil oluşturma HTTP hatası: {response.status_code}")
            return None
            
    except Exception as e:
        print_error(f"Toplu profil oluşturma hatası: {e}")
        return None

async def create_dolphin_profile(api_token: str, proxy_id=None):
    """Dolphin Anty profili oluşturur ve profile ID döner - Tek profil için"""
    
    # Toplu oluşturma fonksiyonunu kullan
    proxy_ids = [proxy_id] if proxy_id else [None]
    profile_ids = await create_dolphin_profiles_bulk(api_token, proxy_ids, 1)
    
    if profile_ids and len(profile_ids) > 0:
        return profile_ids[0]
    else:
        return None

async def start_dolphin_profile(profile_id: str, api_token: str, headless: bool = True):
    """Dolphin profili başlatır ve automation port'u döner - Headless desteği ile"""
    
    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                'http://localhost:3001/v1.0/auth/login-with-token',
                json={'token': api_token},
                headers={'Content-Type': 'application/json'}
            ) as login_response:
                
                if login_response.status == 200:
                    # Headless parametresi ekle
                    headless_param = "&headless=1" if headless else ""
                    start_url = f'http://localhost:3001/v1.0/browser_profiles/{profile_id}/start?automation=1{headless_param}'
                    
                    async with session.get(start_url) as start_response:
                        
                        if start_response.status == 200:
                            result = await start_response.json()
                            if result.get('success'):
                                port = result['automation']['port']
                                if headless:
                                    print_success(f"Profil headless modda başlatıldı (Port: {port})")
                                return port
                            else:
                                print_error(f"Profil başlatma başarısız: {result}")
                                return None
                        else:
                            print_error(f"Profil başlatma HTTP hatası: {start_response.status}")
                            return None
                else:
                    print_error(f"Login başarısız: {login_response.status}")
                    return None
            
    except asyncio.TimeoutError:
        print_error("Profil başlatma timeout")
        return None
    except Exception as e:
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

async def cleanup_specific_profiles(api_token: str, profile_ids):
    """Belirtilen profil ID'lerini siler - Sadece o döngüde oluşturulanları"""
    
    if not profile_ids or len(profile_ids) == 0:
        print_info("Silinecek profil yok")
        return True
    
    try:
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
        
        # Direkt tek tek silme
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
            
    except Exception as e:
        print_error(f"Belirli profil temizleme hatası: {e}")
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
    """Taskkill ile Anty tarayıcılarını zorla kapatır (sessiz)"""
    
    try:
        subprocess.run(['taskkill', '/F', '/IM', 'anty.exe'], 
                      capture_output=True, text=True, timeout=10)

        
        time.sleep(1)
        
        return True
        
    except Exception:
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

async def human_like_navigation(page):
    """İnsan benzeri navigasyon - TAB tuşları ile"""
    
    # TAB tuşları ile navigasyon
    for i in range(9):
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

async def process_gmail_account():
    """Gmail hesap işleme ana fonksiyonu - Proxy desteği ile"""
    global total_attempts, successful_accounts, verification_count
    global timeout_errors, profile_errors, cookie_errors, other_errors, HEADLESS_MODE
    
    start_time = time.time()
    
    API_TOKEN = CONFIG['dolphin']['api_token']
    
    # Sessiz hesap seçimi
    account_data = get_available_account()
    if not account_data:
        print_error("Kullanılabilir hesap bulunamadı")
        other_errors += 1
        return False
    
    profile_id = None
    proxy_id = None
    
    try:
        # Paralel profil kurulumu (headless parametresi ile)
        setup_result, error_msg = await setup_profile_parallel(account_data, API_TOKEN, headless=HEADLESS_MODE)
        
        if not setup_result:
            if "profil oluşturulamadı" in error_msg.lower():
                profile_errors += 1
            elif "cookie" in error_msg.lower():
                cookie_errors += 1
            elif "timeout" in error_msg.lower():
                timeout_errors += 1
            elif "proxy" in error_msg.lower():
                other_errors += 1
            else:
                profile_errors += 1
            
            print_error(error_msg)
            release_account(account_data['id'])
            return False
        
        profile_id, port, proxy_id = setup_result
        
        # Bu noktadan sonra gerçek hesap açma denemesi başlıyor
        total_attempts += 1
        
        # Browser işlemleri
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp(f"http://localhost:{port}")
            contexts = browser.contexts
            if not contexts:
                print_error("Browser context bulunamadı")
                return False
                
            context = contexts[0]
            pages = context.pages
            
            if not pages:
                page = await context.new_page()
            else:
                page = pages[0]
            
            # Sayfa yükleme
            await page.goto(account_data['link'], wait_until="domcontentloaded", timeout=30000)  # 30 saniye
            await page.wait_for_load_state("networkidle", timeout=30000)  # 30 saniye
            
            # Pencere aktivasyonu kaldırıldı
            await page.wait_for_timeout(500)
            
            # İnsan benzeri navigasyon
            await human_like_navigation(page)
            
            await page.wait_for_timeout(500)
            
            # Hata kontrolü
            await page.wait_for_timeout(1000)
            error_selectors = [
                ':has-text("Bir şeyler ters gitti")',
                ':has-text("Something went wrong")',
                ':has-text("Error")',
                ':has-text("Hata")'
            ]
            
            error_found = False
            for selector in error_selectors:
                try:
                    if await page.locator(selector).count() > 0:
                        error_text = await page.locator(selector).first.text_content()
                        print_error(f"Sayfa hatası: {error_text}")
                        error_found = True
                        break
                except:
                    continue
            
            if error_found:
                release_account(account_data['id'])
                return False
            
            # Şifre girişi
            random_password = generate_random_password()
            
            # İlk şifre yazma - Hızlı ama rastgele
            for i, char in enumerate(random_password):
                # Temel rastgele bekleme (daha hızlı aralık)
                base_delay = random.uniform(0.01, 0.18)
                
                # Karakter tipine göre ek faktörler (azaltılmış)
                if i == 0:  # İlk harf - kısa düşünme
                    base_delay += random.uniform(0.02, 0.15)
                elif char.isdigit():  # Rakamlar
                    base_delay += random.uniform(-0.01, 0.12)
                elif char.isupper():  # Büyük harfler
                    base_delay += random.uniform(0.005, 0.15)
                elif char in '!@#$%^&*()':  # Özel karakterler
                    base_delay += random.uniform(0.01, 0.18)
                
                # Rastgele momentum değişiklikleri (azaltılmış)
                momentum = random.choice([-0.05, -0.02, 0, 0.02, 0.05, 0.08])
                base_delay += momentum
                
                # Minimum ve maksimum sınırlar (daha hızlı)
                base_delay = max(0.005, min(0.4, base_delay))
                
                await page.keyboard.type(char)
                await page.wait_for_timeout(int(base_delay * 1000))
                
                # Rastgele düşünme duraklamaları (daha az sıklıkta)
                if random.random() < 0.08:  # %8 ihtimalle
                    think_time = random.uniform(0.05, 0.3)
                    await page.wait_for_timeout(int(think_time * 1000))
                
                # Çok nadir uzun duraklamalar (azaltılmış)
                if random.random() < 0.02:  # %2 ihtimalle
                    forget_time = random.uniform(0.15, 0.6)
                    await page.wait_for_timeout(int(forget_time * 1000))
            
            # TAB ile ikinci alana geç
            await page.wait_for_timeout(random.randint(200, 400))
            await page.keyboard.press('Tab')
            await page.wait_for_timeout(random.randint(100, 300))
            
            # İkinci şifre yazma - Hızlı hafızadan yazma
            for i, char in enumerate(random_password):
                # İkinci yazımda daha hızlı (hafızadan yazma)
                base_delay = random.uniform(0.008, 0.15)
                
                # Karakter tipine göre ek faktörler (azaltılmış)
                if i == 0:  # İlk harf - hafızadan hatırlama
                    base_delay += random.uniform(0.01, 0.12)
                elif char.isdigit():  # Rakamlar
                    base_delay += random.uniform(-0.02, 0.10)
                elif char.isupper():  # Büyük harfler
                    base_delay += random.uniform(0.003, 0.12)
                elif char in '!@#$%^&*()':  # Özel karakterler
                    base_delay += random.uniform(0.005, 0.13)
                
                # Hafıza momentum'u (azaltılmış)
                memory_momentum = random.choice([-0.04, -0.02, 0, 0.02, 0.04, 0.06])
                base_delay += memory_momentum
                
                # Rastgele "parmak kayması" duraklamaları (azaltılmış)
                if random.random() < 0.05:  # %5 ihtimalle
                    base_delay += random.uniform(0.05, 0.25)
                
                # Minimum ve maksimum sınırlar (daha hızlı)
                base_delay = max(0.003, min(0.35, base_delay))
                
                await page.keyboard.type(char)
                await page.wait_for_timeout(int(base_delay * 1000))
                
                # Daha nadir düşünme duraklamaları (azaltılmış)
                if random.random() < 0.04:  # %4 ihtimalle
                    think_time = random.uniform(0.03, 0.2)
                    await page.wait_for_timeout(int(think_time * 1000))
                
                # Çok nadir "şifreyi tekrar hatırlama" duraklamaları (azaltılmış)
                if random.random() < 0.01:  # %1 ihtimalle
                    remember_time = random.uniform(0.1, 0.4)
                    await page.wait_for_timeout(int(remember_time * 1000))
            
            # Enter bas
            await page.wait_for_timeout(random.randint(300, 600))
            await page.keyboard.press('Enter')
            await page.wait_for_timeout(5000)  # Thread sayısı yüksek olduğu için daha uzun bekleme
            
            # URL kontrolü - Telefon onayı var mı?
            current_url = page.url
            
            if "startmtsmsidv" in current_url or "mophoneverification" in current_url:
                print_error("Telefon onayı tespit edildi")
                verification_count += 1
                release_account(account_data['id'])
                return False
            elif "error" in current_url.lower():
                print_error("URL'de error tespit edildi")
                release_account(account_data['id'])
                return False
            
            # Recovery email işlemi
            await page.wait_for_timeout(3000)
            
            recovery_email_selector = 'input[id="recoveryEmailId"]'
            if await page.locator(recovery_email_selector).count() > 0:
                # Random recovery email
                random_string = ''.join(random.choices(string.ascii_lowercase + string.digits, k=12))
                recovery_email = f"{random_string}@hotmail.com"
                
                # Recovery email'i yaz
                await page.locator(recovery_email_selector).fill(recovery_email)
                await page.wait_for_timeout(random.randint(500, 1000))
                
                # Sonraki butonuna bas
                await click_next_button(page, "Recovery email sonrası")
                
                # Gmail adresini al - Daha uzun bekleme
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
                    print_error(f"Gmail adresi alma hatası: {e}")
                
                # Gmail adresi bulunamadıysa hata ver
                if not gmail_address:
                    print_error("Gmail adresi bulunamadı")
                    release_account(account_data['id'])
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
                    
                    print_success(f"HESAP BAŞARIYLA OLUŞTURULDU!")
                    print_info(f"⏱️ Süre: {total_time} saniye")
                    
                    return True
                else:
                    print_error("Veritabanına kaydetme başarısız")
            else:
                print_error("SMS onay tespit edildi")
                verification_count += 1
        
        return False
        
    except Exception as e:
        print_error(f"İşlem hatası: {e}")
        if account_data:
            release_account(account_data['id'])
        return False
    
    except KeyboardInterrupt:
        print_warning("CTRL+C algılandı")
        raise
    finally:
        # Proxy'yi temizle
        if proxy_id:
            try:
                await delete_proxy_from_dolphin(API_TOKEN, proxy_id)
            except Exception:
                pass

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
    global timeout_errors, profile_errors, cookie_errors, other_errors, HEADLESS_MODE
    
    start_time = time.time()
    
    try:
        # Cookie import
        cookie_imported = import_cookie_to_profile(profile_id, account_data['cookie'])
        if not cookie_imported:
            print_error(f"Thread {thread_num}: Cookie import başarısız")
            await delete_proxy_from_dolphin(api_token, proxy_id)
            release_account(account_data['id'])
            return False
        
        # Profil başlatma
        port = await start_dolphin_profile(profile_id, api_token, headless=HEADLESS_MODE)
        if not port:
            print_error(f"Thread {thread_num}: Profil başlatılamadı")
            await delete_proxy_from_dolphin(api_token, proxy_id)
            release_account(account_data['id'])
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
            
            # Sayfa yükleme - Timeout olsa bile devam et
            try:
                await page.goto(account_data['link'], wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_load_state("networkidle", timeout=30000)
            except Exception as e:
                if "net::ERR_TIMED_OUT" in str(e) or "timeout" in str(e).lower():
                    print_warning(f"Thread {thread_num}: Sayfa yükleme timeout, yine de devam ediliyor...")
                    # Timeout olsa bile devam et
                    pass
                else:
                    # Diğer hatalar için çık
                    raise e
            
            await page.wait_for_timeout(500)
            
            # İnsan benzeri navigasyon
            await human_like_navigation(page)
            
            await page.wait_for_timeout(500)
            
            # Hata kontrolü
            await page.wait_for_timeout(1000)
            error_selectors = [
                ':has-text("Bir şeyler ters gitti")',
                ':has-text("Something went wrong")',
                ':has-text("Error")',
                ':has-text("Hata")'
            ]
            
            error_found = False
            for selector in error_selectors:
                try:
                    if await page.locator(selector).count() > 0:
                        error_text = await page.locator(selector).first.text_content()
                        print_error(f"Thread {thread_num}: Sayfa hatası: {error_text}")
                        error_found = True
                        break
                except:
                    continue
            
            if error_found:
                release_account(account_data['id'])
                return False
            
            # Şifre girişi
            random_password = generate_random_password()
            
            # İlk şifre yazma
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
            
            # TAB ile ikinci alana geç
            await page.wait_for_timeout(random.randint(200, 400))
            await page.keyboard.press('Tab')
            await page.wait_for_timeout(random.randint(100, 300))
            
            # İkinci şifre yazma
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
            
            # Enter bas
            await page.wait_for_timeout(random.randint(300, 600))
            await page.keyboard.press('Enter')
            await page.wait_for_timeout(5000)
            
            # URL kontrolü - Telefon onayı var mı?
            current_url = page.url
            
            if "startmtsmsidv" in current_url or "mophoneverification" in current_url:
                print_error(f"Thread {thread_num}: Telefon onayı tespit edildi")
                verification_count += 1
                release_account(account_data['id'])
                return False
            elif "error" in current_url.lower():
                print_error(f"Thread {thread_num}: URL'de error tespit edildi")
                release_account(account_data['id'])
                return False
            
            # Recovery email işlemi
            await page.wait_for_timeout(3000)
            
            recovery_email_selector = 'input[id="recoveryEmailId"]'
            if await page.locator(recovery_email_selector).count() > 0:
                # Random recovery email
                random_string = ''.join(random.choices(string.ascii_lowercase + string.digits, k=12))
                recovery_email = f"{random_string}@hotmail.com"
                
                # Recovery email'i yaz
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
                    release_account(account_data['id'])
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
                    
                    print_success(f"Thread {thread_num}: HESAP BAŞARIYLA OLUŞTURULDU!")
                    print_info(f"Thread {thread_num}: ⏱️ Süre: {total_time} saniye")

                    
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
        # Proxy'yi temizle
        if proxy_id:
            try:
                await delete_proxy_from_dolphin(api_token, proxy_id)
            except Exception:
                pass

async def process_multiple_accounts(thread_count=6):
    """Aynı anda birden fazla hesap işler - Toplu profil oluşturma ile"""
    
    API_TOKEN = CONFIG['dolphin']['api_token']
    
    # 1. Tüm hesapları ve proxy'leri hazırla
    accounts_data = []
    proxy_ids = []
    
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
            
        # Proxy al ve oluştur
        proxy_data = get_random_proxy()
        if not proxy_data:
            print_error(f"Thread {i+1}: Proxy bulunamadı")
            release_account(account_data['id'])
            continue
            
        proxy_id = await create_proxy_in_dolphin(API_TOKEN, proxy_data)
        if not proxy_id:
            print_error(f"Thread {i+1}: Proxy oluşturulamadı")
            release_account(account_data['id'])
            continue
            
        accounts_data.append(account_data)
        proxy_ids.append(proxy_id)
    
    if not accounts_data:
        print_error("Hiç hesap hazırlanamadı")
        return 0
    
    # 2. Tüm profilleri toplu oluştur
    print_info(f"{len(accounts_data)} profil toplu oluşturuluyor...")
    profile_ids = await create_dolphin_profiles_bulk(API_TOKEN, proxy_ids, len(accounts_data))
    
    if not profile_ids or len(profile_ids) != len(accounts_data):
        print_error("Toplu profil oluşturma başarısız")
        # Proxy'leri temizle
        for proxy_id in proxy_ids:
            await delete_proxy_from_dolphin(API_TOKEN, proxy_id)
        # Hesapları serbest bırak
        for account_data in accounts_data:
            release_account(account_data['id'])
        return 0
    
    # 3. Her profil için paralel işlem başlat
    tasks = []
    for i, (account_data, profile_id, proxy_id) in enumerate(zip(accounts_data, profile_ids, proxy_ids)):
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
    
    # İşlemler bittikten sonra sadece bu döngüde oluşturulan profilleri sil
    print_info(f"Bu döngüde oluşturulan {len(profile_ids)} profil siliniyor...")
    await cleanup_specific_profiles(API_TOKEN, profile_ids)
    
    return successful_count

async def main():
    """Ana döngü - Multi-threaded Proxy ile çalışır"""
    
    global total_attempts, successful_accounts, HEADLESS_MODE
    
    API_TOKEN = CONFIG['dolphin']['api_token']
    
    print_header("MULTİ-THREADED PROXY SİSTEMİ: Gmail Hesap Oluşturma")
    
    # Proxy dosyasını kontrol et
    proxies = load_proxies()
    if not proxies:
        print_error("proxyler.txt dosyası bulunamadı veya boş!")
        print_info("Lütfen proxyler.txt dosyasına ip:port formatında proxy'ler ekleyin.")
        return
    else:
        print_success(f"{len(proxies)} proxy yüklendi!")
    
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
    
    # Headless mod seçeneği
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
    
    print_info(f"Proxy sistemi ile {THREAD_COUNT} thread ile paralel çalışır")
    print_info("Her profil için rastgele proxy kullanılacak")
    print_info(f"Headless mod: {'Açık' if HEADLESS_MODE else 'Kapalı'}")
    print_warning("IP değiştirme sistemi devre dışı - Proxy'ler kullanılıyor")
    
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
            
            print_header(f"DÖNGÜ {cycle_count} - {THREAD_COUNT} PARALEL THREAD (PROXY)")
            print_stats()
            
            # Temizlik işlemleri (her döngüde)
            print_info("🧹 Klasör temizleme işlemleri...")
            cleanup_browser_profiles_folder()
            cleanup_dolphin_logs()
            
            # Dolphin Anty durum kontrolü kaldırıldı - hızlı devam
            
            # Kısa bekleme
            await asyncio.sleep(3)
            
            # Multi-threaded Gmail hesap işlemi
            print_info(f"{THREAD_COUNT} thread başlatılıyor...")
            successful_count = await process_multiple_accounts(THREAD_COUNT)
            
            # Sadece taskkill - Profil silme yok
            force_kill_anty_browsers()
            await asyncio.sleep(2)
            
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
