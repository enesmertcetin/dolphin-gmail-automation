import json
import random
import asyncio
import aiohttp
import string
import requests
from playwright.async_api import async_playwright
import time
import glob
import os

# Türkçe karakter değişimi
def replace_turkish_characters(text):
    char_map = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return text.translate(char_map)

# Rastgele kullanıcı oluşturucu
def generate_random_user():
    # Türkçe karakterli isimler (form için)
    turkish_names = ["Ayşe", "Fatma", "Zeynep", "Elif", "Meryem", "Hatice", "Esra", "Emine", "Selin", "Gül"]
    turkish_surnames = ["Yılmaz", "Çelik", "Demir", "Kaya", "Şahin", "Yıldız", "Özdemir", "Kılıç", "Aslan", "Kurt"]

    try:
        response = requests.get("https://randomuser.me/api/?gender=female&nat=tr", timeout=10)
        if response.status_code == 200:
            data = response.json()
            user_data = data.get("results", [{}])[0]
            first = user_data.get("name", {}).get("first", "")
            last = user_data.get("name", {}).get("last", "")

            if first and last:
                # İsim ve soyisim - baş harf büyük, Türkçe karakterli
                name = first.capitalize()
                surname = last.capitalize()
                
                # Username için Türkçe karaktersiz versiyonlar
                name_for_username = replace_turkish_characters(first.lower())
                surname_for_username = replace_turkish_characters(last.lower())
                
                # Farklı username formatları (küçük harf, Türkçe karaktersiz, az rakam çok harf)
                random_letters_2 = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=2))
                random_letters_3 = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=3))
                random_numbers_2 = random.randint(10, 99)
                
                username_formats = [
                    f"{name_for_username}{surname_for_username}{random_letters_2}",  # isim+soyisim+2harf
                    f"{name_for_username}{surname_for_username}{random_letters_3}",  # isim+soyisim+3harf
                    f"{name_for_username}{random_letters_2}{surname_for_username}",  # isim+2harf+soyisim
                    f"{name_for_username}{random_letters_3}{random_numbers_2}",  # isim+3harf+2rakam
                    f"{name_for_username}{random_numbers_2}{random_letters_2}"  # isim+2rakam+2harf
                ]
                username = random.choice(username_formats).lower()
                password = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
                
                # Rastgele doğum tarihi (18-65 yaş arası)
                birth_year = random.randint(1959, 2006)
                birth_month = random.randint(1, 12)
                birth_day = random.randint(1, 28)  # 28'e kadar güvenli
                
                return name, surname, username, password, birth_year, birth_month, birth_day
    except Exception as e:
        print(f"[generate_random_user] API hatası: {e}")

    # 👇 DAİMA fallback çalışır
    # İsim ve soyisim - baş harf büyük, Türkçe karakterli
    name = random.choice(turkish_names)
    surname = random.choice(turkish_surnames)
    
    # Username için Türkçe karaktersiz versiyonlar
    name_for_username = replace_turkish_characters(name.lower())
    surname_for_username = replace_turkish_characters(surname.lower())
    
    # Farklı username formatları (küçük harf, Türkçe karaktersiz, az rakam çok harf)
    random_letters_2 = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=2))
    random_letters_3 = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz', k=3))
    random_numbers_2 = random.randint(10, 99)
    
    username_formats = [
        f"{name_for_username}{surname_for_username}{random_letters_2}",  # isim+soyisim+2harf
        f"{name_for_username}{surname_for_username}{random_letters_3}",  # isim+soyisim+3harf
        f"{name_for_username}{random_letters_2}{surname_for_username}",  # isim+2harf+soyisim
        f"{name_for_username}{random_letters_3}{random_numbers_2}",  # isim+3harf+2rakam
        f"{name_for_username}{random_numbers_2}{random_letters_2}"  # isim+2rakam+2harf
    ]
    username = random.choice(username_formats).lower()
    password = ''.join(random.choices(string.ascii_lowercase + string.digits, k=10))
    
    # Rastgele doğum tarihi (18-65 yaş arası)
    birth_year = random.randint(1959, 2006)
    birth_month = random.randint(1, 12)
    birth_day = random.randint(1, 28)  # 28'e kadar güvenli
    
    return name, surname, username, password, birth_year, birth_month, birth_day

def get_random_cookie():
    """Cookies klasöründen rastgele bir cookie dosyası seçer ve içeriğini döner"""
    
    # Cookies klasöründeki tüm txt dosyalarını listele
    cookie_files = glob.glob("cookies/*.txt")
    
    if not cookie_files:
        print("❌ Cookies klasöründe hiç cookie dosyası bulunamadı!")
        return None
    
    # Rastgele bir dosya seç
    random_cookie_file = random.choice(cookie_files)
    
    try:
        # Dosyayı oku ve JSON olarak parse et
        with open(random_cookie_file, 'r', encoding='utf-8') as file:
            cookie_data = json.load(file)
        
        print(f"✅ Random cookie seçildi: {os.path.basename(random_cookie_file)}")
        print(f"📊 Cookie sayısı: {len(cookie_data)}")
        
        return cookie_data
    
    except Exception as e:
        print(f"❌ Cookie dosyası okuma hatası ({random_cookie_file}): {e}")
        return None

def import_cookie_to_profile(profile_id, cookies_data, profile_number):
    """Belirtilen profile ID'ye cookie'leri import eder"""
    
    if not cookies_data:
        print(f"❌ Profil {profile_number}: Import edilecek cookie verisi yok!")
        return False
    
    url = "http://localhost:3001/v1.0/cookies/import"
    
    payload = {
        "cookies": cookies_data,
        "profileId": profile_id,
        "transfer": 0,
        "cloudSyncDisabled": False
    }
    
    headers = {
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Profil {profile_number}: Cookie import başarılı!")
            return True
        else:
            print(f"❌ Profil {profile_number}: Cookie import hatası - HTTP {response.status_code}")
            print(f"📋 Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Profil {profile_number}: Cookie import request hatası: {e}")
        return False

def import_random_cookie_to_profile(profile_id, profile_number):
    """Rastgele cookie seçip belirtilen profile'a import eder"""
    
    print(f"\n🍪 Profil {profile_number}: Random cookie import işlemi başlıyor...")
    
    # Random cookie seç
    cookie_data = get_random_cookie()
    
    if not cookie_data:
        return False
    
    # Cookie'yi profile'a import et
    success = import_cookie_to_profile(profile_id, cookie_data, profile_number)
    
    if success:
        print(f"🎉 Profil {profile_number}: Random cookie import tamamlandı!")
    else:
        print(f"❌ Profil {profile_number}: Random cookie import başarısız!")
    
    return success

async def fetch_random_webgl_fingerprint(api_token: str, platform: str = "windows"):
    """Dolphin Anty API'sinden rastgele WebGL fingerprint çeker"""
    
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        # WebGL fingerprint çek
        webgl_url = f"https://anty-api.com/fingerprints/webgl?browser_type=anty&platform={platform}"
        
        async with aiohttp.ClientSession() as session:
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

async def fetch_random_useragent(api_token: str, platform: str = "windows", browser_version: str = "120"):
    """Dolphin Anty API'sinden rastgele User Agent çeker"""
    
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        # User Agent çek
        ua_url = f"https://dolphin-anty-api.com/fingerprints/useragent?browser_type=anty&browser_version={browser_version}&platform={platform}"
        
        async with aiohttp.ClientSession() as session:
            async with session.get(ua_url, headers=headers) as response:
                if response.status == 200:
                    ua_data = await response.json()
                    
                    if ua_data and 'data' in ua_data:
                        return ua_data['data']
                    else:
                        raise Exception("User Agent API'den geçersiz format")
                else:
                    raise Exception(f"User Agent API HTTP Error: {response.status}")
            
    except Exception as e:
        raise e

async def create_dolphin_profile(api_token: str, profile_number: int):
    """Dolphin Anty profili oluşturur ve profile ID döner"""
    
    platform = "windows"
    browser_version = str(random.randint(115, 125))
    
    print(f"🚀 Profil {profile_number}: API'den rastgele fingerprint çekiliyor...")
    
    try:
        # API'den rastgele fingerprint'leri çek
        webgl_data = await fetch_random_webgl_fingerprint(api_token, platform)
        # Sabit user agent kullan
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    except Exception as e:
        print(f"❌ Profil {profile_number}: API'den veri çekilemedi: {e}")
        return None
    
    profile_name = f"MultiProfile-{profile_number}-{random.randint(100, 999)}"
    
    # webgl2Maximum için boş JSON (API'den gelmediği için)
    webgl2_max_str = json.dumps({})
    
    # Profile payload'ı oluştur
    payload = {
        "name": profile_name,
        "tags": ["multi-profile", f"profile-{profile_number}"],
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
            "resolution": random.choice(["2560x1440"])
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
        }
    }
    
    print(f"📝 Profil {profile_number}: {profile_name}")
    print(f"   WebGL: {webgl_data['vendor'][:30]}...")
    print(f"   Screen: {payload['screen']['resolution']}")
    
    # Profile oluştur
    url = "https://dolphin-anty-api.com/browser_profiles"
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=json.dumps(payload)) as response:
                if response.status == 200:
                    result = await response.json()
                    if result.get('success'):
                        profile_id = result['browserProfileId']
                        print(f"✅ Profil {profile_number}: Oluşturuldu (ID: {profile_id})")
                        return profile_id
                    else:
                        print(f"❌ Profil {profile_number}: Success false: {result}")
                        return None
                else:
                    print(f"❌ Profil {profile_number}: HTTP Error: {response.status}")
                    return None
            
    except Exception as e:
        print(f"❌ Profil {profile_number}: Error: {e}")
        return None

async def start_dolphin_profile(profile_id: str, api_token: str, profile_number: int):
    """Dolphin profili başlatır ve automation port'u döner"""
    
    try:
        async with aiohttp.ClientSession() as session:
            # Login
            async with session.post(
                'http://localhost:3001/v1.0/auth/login-with-token',
                json={'token': api_token},
                headers={'Content-Type': 'application/json'}
            ) as login_response:
                
                if login_response.status == 200:
                    # Start profile
                    async with session.get(
                        f'http://localhost:3001/v1.0/browser_profiles/{profile_id}/start?automation=1'
                    ) as start_response:
                        
                        if start_response.status == 200:
                            result = await start_response.json()
                            if result.get('success'):
                                port = result['automation']['port']
                                print(f"🚀 Profil {profile_number}: Başlatıldı (Port: {port})")
                                return port
                            else:
                                print(f"❌ Profil {profile_number}: Start failed: {result}")
                                return None
                        else:
                            print(f"❌ Profil {profile_number}: Start error: {start_response.status}")
                            return None
                else:
                    print(f"❌ Profil {profile_number}: Login failed: {login_response.status}")
                    return None
            
    except Exception as e:
        print(f"❌ Profil {profile_number}: Start error: {e}")
        return None

async def stop_dolphin_profile(profile_id: str, profile_number: int):
    """Dolphin profili durdurur"""
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f'http://localhost:3001/v1.0/browser_profiles/{profile_id}/stop') as response:
                if response.status == 200:
                    print(f"🛑 Profil {profile_number}: Durduruldu")
                else:
                    print(f"❌ Profil {profile_number}: Stop error: {response.status}")
    except Exception as e:
        print(f"❌ Profil {profile_number}: Stop error: {e}")

async def random_mouse_movement(page, profile_number: int):
    """Rastgele mouse hareketleri - bot tespitini zorlaştırır"""
    
    # Sayfanın boyutlarını al
    viewport = await page.viewport_size()
    width = viewport['width'] if viewport else 1200
    height = viewport['height'] if viewport else 800
    
    # Rastgele mouse hareketi türü seç
    movement_type = random.choice(['small_wiggle', 'page_scan', 'element_hover', 'scroll_area'])
    
    if movement_type == 'small_wiggle':
        # Küçük titreme hareketleri (nervozluk simülasyonu)
        current_pos = await page.evaluate('() => ({ x: window.mouseX || 500, y: window.mouseY || 300 })')
        for _ in range(random.randint(2, 5)):
            new_x = max(0, min(width, current_pos['x'] + random.randint(-20, 20)))
            new_y = max(0, min(height, current_pos['y'] + random.randint(-20, 20)))
            await page.mouse.move(new_x, new_y)
            await page.wait_for_timeout(random.randint(50, 150))
            
    elif movement_type == 'page_scan':
        # Sayfayı tarama hareketi (okuma simülasyonu)
        start_x = random.randint(100, width - 100)
        start_y = random.randint(100, 200)
        await page.mouse.move(start_x, start_y)
        
        # Zigzag okuma hareketi
        for i in range(random.randint(3, 6)):
            end_x = random.randint(100, width - 100)
            end_y = start_y + (i * random.randint(30, 80))
            await page.mouse.move(end_x, end_y)
            await page.wait_for_timeout(random.randint(200, 500))
            
    elif movement_type == 'element_hover':
        # Rastgele elementlerin üzerine hover
        try:
            elements = await page.locator('button, input, a, div[role="button"]').all()
            if elements:
                element = random.choice(elements[:5])  # İlk 5 elementen birini seç
                await element.hover()
                await page.wait_for_timeout(random.randint(300, 700))
        except:
            pass
            
    elif movement_type == 'scroll_area':
        # Scroll alanında mouse hareketi
        scroll_x = random.randint(width//4, 3*width//4)
        scroll_y = random.randint(height//4, 3*height//4)
        await page.mouse.move(scroll_x, scroll_y)
        await page.wait_for_timeout(random.randint(100, 300))

async def human_like_click(page, selector: str, profile_number: int):
    """İnsan benzeri tıklama - mouse hareketi ile birlikte"""
    
    element = page.locator(selector)
    
    # Element'in koordinatlarını al
    box = await element.bounding_box()
    if not box:
        await element.click()
        return
    
    # Element'in merkez koordinatları
    center_x = box['x'] + box['width'] / 2
    center_y = box['y'] + box['height'] / 2
    
    # Biraz rastgelelik ekle (tam merkeze değil)
    click_x = center_x + random.randint(-5, 5)
    click_y = center_y + random.randint(-5, 5)
    
    # Önce mouse'u element'e yakın bir yere götür
    approach_x = click_x + random.randint(-50, 50)
    approach_y = click_y + random.randint(-50, 50)
    await page.mouse.move(approach_x, approach_y)
    await page.wait_for_timeout(random.randint(100, 300))
    
    # Sonra element'e doğru hareket et
    await page.mouse.move(click_x, click_y)
    await page.wait_for_timeout(random.randint(50, 200))
    
    # Hover efekti
    await element.hover()
    await page.wait_for_timeout(random.randint(100, 300))
    
    # Tıkla
    await page.mouse.click(click_x, click_y)
    await page.wait_for_timeout(random.randint(100, 300))

async def ultra_human_typing(page, selector: str, text: str, profile_number: int):
    """Ultra gerçekçi insan yazma - Google'ın bot tespitini geçmek için"""
    
    element = page.locator(selector)
    
    # Element'e tıkla
    await element.click()
    await page.wait_for_timeout(random.randint(300, 700))
    
    # Yazma öncesi düşünme (cursor yanıp sönme simülasyonu)
    await page.wait_for_timeout(random.randint(500, 1500))
    
    # %60 şans ile hata yapma ve düzeltme
    if random.random() < 0.6:
        # Yanlış başlangıç
        wrong_start = random.choice(['q', 'w', 'a', 's', 'z', 'x'])
        await element.type(wrong_start, delay=random.randint(80, 200))
        await page.wait_for_timeout(random.randint(200, 500))
        
        # Fark etme ve silme
        await page.keyboard.press('Backspace')
        await page.wait_for_timeout(random.randint(300, 600))
        print(f"🔄 Profil {profile_number}: Başlangıç hatası düzeltildi")
    
    # Metni karakter karakter yaz
    for i, char in enumerate(text):
        # Her karakter için farklı hız
        char_delay = random.randint(80, 300)
        
        # %15 şans ile hata yapma
        if random.random() < 0.15 and i > 0:
            # Yanlış karakter
            wrong_char = random.choice('qwertyuiopasdfghjklzxcvbnm')
            await element.type(wrong_char, delay=random.randint(60, 150))
            await page.wait_for_timeout(random.randint(100, 400))
            
            # Silme
            await page.keyboard.press('Backspace')
            await page.wait_for_timeout(random.randint(200, 500))
            print(f"🔄 Profil {profile_number}: Yazım hatası düzeltildi ({char})")
        
        # Doğru karakteri yaz
        await element.type(char, delay=char_delay)
        
        # %20 şans ile duraklama
        if random.random() < 0.2:
            pause_type = random.choice(['short', 'medium', 'long'])
            if pause_type == 'short':
                await page.wait_for_timeout(random.randint(100, 300))
            elif pause_type == 'medium':
                await page.wait_for_timeout(random.randint(400, 800))
            else:  # long - düşünme
                await page.wait_for_timeout(random.randint(1000, 2000))
        
        # %10 şans ile geri gitme ve tekrar yazma
        if random.random() < 0.1 and i > 2:
            # Son 2-3 karakteri sil
            delete_count = random.randint(1, min(3, i))
            for _ in range(delete_count):
                await page.keyboard.press('Backspace')
                await page.wait_for_timeout(random.randint(50, 150))
            
            await page.wait_for_timeout(random.randint(300, 700))
            
            # Tekrar yaz
            rewrite_text = text[i-delete_count+1:i+1]
            for rewrite_char in rewrite_text:
                await element.type(rewrite_char, delay=random.randint(60, 200))
                await page.wait_for_timeout(random.randint(50, 150))
            
            print(f"🔄 Profil {profile_number}: Geri gitme ve tekrar yazma")
    
    # Yazma sonrası kontrol (cursor hareket simülasyonu)
    await page.wait_for_timeout(random.randint(200, 600))
    
    # %30 şans ile sona gitme ve kontrol etme
    if random.random() < 0.3:
        await page.keyboard.press('End')
        await page.wait_for_timeout(random.randint(200, 500))
        await page.keyboard.press('Home')
        await page.wait_for_timeout(random.randint(200, 500))
        await page.keyboard.press('End')
        print(f"🔄 Profil {profile_number}: Yazı kontrolü yapıldı")

async def human_like_typing(page, selector: str, text: str, profile_number: int):
    """İnsan benzeri yazma - her harf farklı hızda, bazen hata yapar, siler, düzeltir"""
    
    element = page.locator(selector)
    
    # İnsan benzeri tıklama
    await human_like_click(page, selector, profile_number)
    await page.wait_for_timeout(random.randint(200, 500))
    
    # Yazma öncesi rastgele mouse hareketi
    if random.random() < 0.3:  # %30 şans
        await random_mouse_movement(page, profile_number)
    
    # Bazen hata yapma şansı
    if random.random() < 0.3:  # %30 hata yapma şansı
        # Yanlış karakter yaz
        wrong_char = random.choice('qwertyuiop')
        wrong_char_delay = random.randint(60, 180)  # Her hata için farklı hız
        await element.type(wrong_char, delay=wrong_char_delay)
        await page.wait_for_timeout(random.randint(300, 800))
        
        # Sil
        await page.keyboard.press('Backspace')
        await page.wait_for_timeout(random.randint(200, 400))
        print(f"🔄 Profil {profile_number}: Yazım hatası düzeltildi")
    
    # Gerçek metni yaz - her harf için farklı hız
    for i, char in enumerate(text):
        # Her harf için tamamen farklı yazım hızı (50-250ms arası)
        char_delay = random.randint(50, 250)
        await element.type(char, delay=char_delay)
        
        # Bazen ekstra duraklama (düşünme anları)
        if random.random() < 0.15:  # %15 duraklama şansı
            thinking_pause = random.randint(200, 800)
            await page.wait_for_timeout(thinking_pause)
            
            # Düşünme sırasında mouse hareketi
            if random.random() < 0.5:
                await random_mouse_movement(page, profile_number)
        
        # Bazen çok kısa duraklamalar (parmak kaldırma)
        elif random.random() < 0.25:  # %25 kısa duraklama şansı
            micro_pause = random.randint(50, 150)
            await page.wait_for_timeout(micro_pause)
        
        # Bazı harflerde hız değişimi (yorgunluk/heyecan simülasyonu)
        if i > 0 and random.random() < 0.2:  # %20 hız değişimi şansı
            # Bir sonraki harf için hız ayarla
            if random.random() < 0.5:
                # Yavaşla (yorgunluk)
                next_delay_modifier = random.randint(100, 200)
            else:
                # Hızlan (alışma)
                next_delay_modifier = random.randint(30, 80)
            
            if i + 1 < len(text):
                await page.wait_for_timeout(random.randint(10, 50))
    
    # Yazma sonrası rastgele mouse hareketi
    if random.random() < 0.2:  # %20 şans
        await random_mouse_movement(page, profile_number)

async def create_gmail_account(port: int, profile_number: int):
    """Gmail hesap oluşturma işlemi"""
    
    print(f"\n🎭 Profil {profile_number}: Gmail hesap oluşturma başlıyor...")
    
    # Rastgele kullanıcı bilgileri oluştur
    name, surname, username, password, birth_year, birth_month, birth_day = generate_random_user()
    print(f"👤 Profil {profile_number}: Kullanıcı bilgileri - {name} {surname} ({username})")
    print(f"📅 Profil {profile_number}: Doğum tarihi - {birth_day}/{birth_month}/{birth_year}")
    
    async with async_playwright() as p:
        try:
            # Chrome'a DevTools Protocol ile bağlan
            browser = await p.chromium.connect_over_cdp(f"http://localhost:{port}")
            
            # Mevcut context'i al
            contexts = browser.contexts
            if not contexts:
                print(f"❌ Profil {profile_number}: Browser context bulunamadı")
                return
                
            context = contexts[0]
            pages = context.pages
            
            if not pages:
                page = await context.new_page()
            else:
                page = pages[0]
            
            print(f"✅ Profil {profile_number}: Playwright bağlandı")
            
            # Gmail login sayfasına git
            gmail_login_url = "https://accounts.google.com/ServiceLogin/signinchooser?hl=tr&service=mail&flowName=GlifWebSignIn&flowEntry=ServiceLogin"
            print(f"🌐 Profil {profile_number}: Gmail login sayfasına gidiyor...")
            
            await page.goto(gmail_login_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=15000)
            
            print(f"✅ Profil {profile_number}: Gmail login sayfası yüklendi")
            
            # Önce "Başka bir hesap kullan" butonunu kontrol et
            try:
                use_another_account_selectors = [
                    'text="Başka bir hesap kullan"',
                    'button:has-text("Başka bir hesap kullan")',
                    'span:has-text("Başka bir hesap kullan")',
                    '[data-action="addaccount"]',
                    'div:has-text("Başka bir hesap kullan")'
                ]
                
                another_account_clicked = False
                for selector in use_another_account_selectors:
                    try:
                        if await page.locator(selector).count() > 0:
                            print(f"🔍 Profil {profile_number}: 'Başka bir hesap kullan' butonu bulundu - önce ona tıklanıyor")
                            await human_like_click(page, selector, profile_number)
                            await page.wait_for_timeout(3000)
                            another_account_clicked = True
                            break
                    except:
                        continue
                
                if another_account_clicked:
                    print(f"✅ Profil {profile_number}: 'Başka bir hesap kullan' butonuna tıklandı")
                else:
                    print(f"ℹ️ Profil {profile_number}: 'Başka bir hesap kullan' butonu bulunamadı, direkt 'Hesap oluşturun' aranıyor")
                
                # Şimdi "Hesap oluşturun" butonunu ara ve tıkla
                create_account_selectors = [
                    'text="Hesap oluşturun"',
                    '[data-action="create"]',
                    'a[href*="signup"]',
                    'button:has-text("Hesap oluşturun")',
                    'span:has-text("Hesap oluşturun")'
                ]
                
                account_created = False
                for selector in create_account_selectors:
                    try:
                        if await page.locator(selector).count() > 0:
                            print(f"🔍 Profil {profile_number}: 'Hesap oluşturun' butonu bulundu")
                            await human_like_click(page, selector, profile_number)
                            await page.wait_for_timeout(2000)
                            account_created = True
                            break
                    except:
                        continue
                
                if not account_created:
                    print(f"❌ Profil {profile_number}: 'Hesap oluşturun' butonu bulunamadı")
                    return
                
                # "Kişisel kullanımım için" seçeneğini ara ve tıkla
                try:
                    personal_use_selectors = [
                        'text="Kişisel kullanımım için"',
                        'span:has-text("Kişisel kullanımım için")',
                        '[data-value="personal"]',
                        'button:has-text("Kişisel")'
                    ]
                    
                    personal_selected = False
                    for selector in personal_use_selectors:
                        try:
                            if await page.locator(selector).count() > 0:
                                print(f"🔍 Profil {profile_number}: 'Kişisel kullanımım için' seçeneği bulundu")
                                await page.locator(selector).first.click()
                                await page.wait_for_timeout(3000)
                                personal_selected = True
                                break
                        except:
                            continue
                    
                    if not personal_selected:
                        print(f"⚠️ Profil {profile_number}: 'Kişisel kullanımım için' seçeneği bulunamadı, devam ediliyor...")
                
                except Exception as e:
                    print(f"ℹ️ Profil {profile_number}: Kişisel kullanım seçimi hatası: {e}")
                
                # Ad ve soyad alanlarını doldur
                await page.wait_for_timeout(2000)
                
                # Ad alanını güvenli şekilde doldur - Spesifik ID
                name_selector = 'input[id="firstName"]'
                name_filled = False
                try:
                    if await page.locator(name_selector).count() > 0:
                        print(f"🔍 Profil {profile_number}: Ad alanı bulundu (id=firstName)")
                        
                        # Element'i al ve güvenli şekilde tıkla
                        element = page.locator(name_selector).first
                        await element.click()
                        await page.wait_for_timeout(random.randint(200, 500))
                        
                        # Metni karakter karakter yaz
                        for char in name:
                            await element.type(char, delay=random.randint(50, 250))
                        
                        print(f"✅ Profil {profile_number}: Ad alanı dolduruldu: {name}")
                        name_filled = True
                    else:
                        print(f"❌ Profil {profile_number}: Ad alanı bulunamadı (id=firstName)")
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Ad yazma hatası: {e}")
                
                if not name_filled:
                    print(f"❌ Profil {profile_number}: Ad alanı yazılamadı")
                    return
                
                await page.wait_for_timeout(random.randint(500, 1000))
                
                # Soyad alanını güvenli şekilde doldur - Spesifik Name
                surname_selector = 'input[name="lastName"]'
                surname_filled = False
                try:
                    if await page.locator(surname_selector).count() > 0:
                        print(f"🔍 Profil {profile_number}: Soyad alanı bulundu (name=lastName)")
                        
                        # Element'i al ve güvenli şekilde tıkla
                        element = page.locator(surname_selector).first
                        await element.click()
                        await page.wait_for_timeout(random.randint(200, 500))
                        
                        # Metni karakter karakter yaz
                        for char in surname:
                            await element.type(char, delay=random.randint(50, 250))
                        
                        print(f"✅ Profil {profile_number}: Soyad alanı dolduruldu: {surname}")
                        surname_filled = True
                    else:
                        print(f"❌ Profil {profile_number}: Soyad alanı bulunamadı (name=lastName)")
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Soyad yazma hatası: {e}")
                
                if not surname_filled:
                    print(f"❌ Profil {profile_number}: Soyad alanı yazılamadı")
                    # Soyad yazılamasa bile devam et
                    print(f"ℹ️ Profil {profile_number}: Soyad olmadan devam ediliyor...")
                
                await page.wait_for_timeout(random.randint(1000, 2000))
                
                # "Sonraki" butonunu ara ve tıkla
                next_button_selectors = [
                    'button:has-text("Sonraki")',
                    'button[type="submit"]',
                    'button:has-text("Next")',
                    '[data-action="next"]',
                    'button[jsname="LgbsSe"]'
                ]
                
                next_clicked = False
                for selector in next_button_selectors:
                    try:
                        if await page.locator(selector).count() > 0:
                            print(f"🔍 Profil {profile_number}: 'Sonraki' butonu bulundu")
                            await page.locator(selector).first.click()
                            await page.wait_for_timeout(3000)
                            next_clicked = True
                            break
                    except:
                        continue
                
                if not next_clicked:
                    print(f"⚠️ Profil {profile_number}: 'Sonraki' butonu bulunamadı")
                
                # Doğum tarihi ve cinsiyet sayfası
                await page.wait_for_timeout(2000)
                
                # Doğum günü seçimi - Güvenli yazma
                day_input_selector = 'input[name="day"]'
                try:
                    if await page.locator(day_input_selector).count() > 0:
                        element = page.locator(day_input_selector).first
                        await element.click()
                        await page.wait_for_timeout(random.randint(200, 500))
                        
                        for char in str(birth_day):
                            await element.type(char, delay=random.randint(50, 250))
                        
                        print(f"✅ Profil {profile_number}: Doğum günü yazıldı: {birth_day}")
                    else:
                        print(f"❌ Profil {profile_number}: Doğum günü alanı bulunamadı")
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Doğum günü yazma hatası: {e}")
                
                await page.wait_for_timeout(random.randint(300, 600))
                
                # Doğum ayı seçimi - Spesifik XPath
                month_names = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", 
                              "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
                
                month_selected = False
                try:
                    # Doğum tarihi dropdown'u (birinci dropdown)
                    month_dropdown_xpath = '(//*[@aria-haspopup="listbox"])[1]'
                    
                    if await page.locator(f'xpath={month_dropdown_xpath}').count() > 0:
                        print(f"🔍 Profil {profile_number}: Doğum ayı dropdown'u bulundu")
                        await page.locator(f'xpath={month_dropdown_xpath}').click()
                        await page.wait_for_timeout(1000)
                        
                        # Keyboard ile Mart seçimi (Down Down Enter)
                        await page.keyboard.press('ArrowDown')  # İkinci seçenek (Şubat)
                        await page.wait_for_timeout(200)
                        await page.keyboard.press('ArrowDown')  # Üçüncü seçenek (Mart)
                        await page.wait_for_timeout(200)
                        await page.keyboard.press('Enter')     # Mart'ı seç
                        await page.wait_for_timeout(500)
                        
                        print(f"✅ Profil {profile_number}: Doğum ayı seçildi: Mart (keyboard ile)")
                        month_selected = True
                    else:
                        print(f"❌ Profil {profile_number}: Doğum ayı dropdown'u bulunamadı")
                        
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Doğum ayı seçimi hatası: {e}")
                
                await page.wait_for_timeout(random.randint(300, 600))
                
                # Doğum yılı seçimi - Güvenli yazma
                year_input_selector = 'input[name="year"]'
                try:
                    if await page.locator(year_input_selector).count() > 0:
                        element = page.locator(year_input_selector).first
                        await element.click()
                        await page.wait_for_timeout(random.randint(200, 500))
                        
                        for char in str(birth_year):
                            await element.type(char, delay=random.randint(50, 250))
                        
                        print(f"✅ Profil {profile_number}: Doğum yılı yazıldı: {birth_year}")
                    else:
                        print(f"❌ Profil {profile_number}: Doğum yılı alanı bulunamadı")
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Doğum yılı yazma hatası: {e}")
                
                await page.wait_for_timeout(random.randint(500, 1000))
                
                # Cinsiyet seçimi - Spesifik XPath
                gender_selected = False
                try:
                    # Cinsiyet dropdown'u (ikinci dropdown)
                    gender_dropdown_xpath = '(//*[@aria-haspopup="listbox"])[2]'
                    
                    if await page.locator(f'xpath={gender_dropdown_xpath}').count() > 0:
                        print(f"🔍 Profil {profile_number}: Cinsiyet dropdown'u bulundu")
                        await page.locator(f'xpath={gender_dropdown_xpath}').click()
                        await page.wait_for_timeout(1000)
                        
                        # Kadın seçeneğini seç (ikinci data-value="2")
                        gender_option_xpath = '(//li[@data-value="2"])[2]'
                        
                        if await page.locator(f'xpath={gender_option_xpath}').count() > 0:
                            await page.locator(f'xpath={gender_option_xpath}').click()
                            print(f"✅ Profil {profile_number}: Cinsiyet seçildi: Kadın")
                            gender_selected = True
                        else:
                            print(f"❌ Profil {profile_number}: Kadın seçeneği bulunamadı")
                    else:
                        print(f"❌ Profil {profile_number}: Cinsiyet dropdown'u bulunamadı")
                        
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Cinsiyet seçimi hatası: {e}")
                
                if not gender_selected:
                    print(f"❌ Profil {profile_number}: Cinsiyet seçilemedi")
                
                await page.wait_for_timeout(random.randint(1000, 2000))
                
                # İkinci "Sonraki" butonunu ara ve tıkla (doğum tarihi/cinsiyet sayfasından sonra)
                next_button_selectors_2 = [
                    'button:has-text("Sonraki")',
                    'button[type="submit"]',
                    'button:has-text("Next")',
                    '[data-action="next"]',
                    'button[jsname="LgbsSe"]'
                ]
                
                next_clicked_2 = False
                for selector in next_button_selectors_2:
                    try:
                        if await page.locator(selector).count() > 0:
                            print(f"🔍 Profil {profile_number}: İkinci 'Sonraki' butonu bulundu")
                            await page.locator(selector).first.click()
                            await page.wait_for_timeout(3000)
                            next_clicked_2 = True
                            break
                    except:
                        continue
                
                if not next_clicked_2:
                    print(f"⚠️ Profil {profile_number}: İkinci 'Sonraki' butonu bulunamadı")
                
                # Sonraki sayfayı bekle
                await page.wait_for_timeout(3000)
                
                # "Kendi Gmail adresinizi oluşturun" kontrolü ve tıklama
                try:
                    create_gmail_xpath = '//*[text()="Kendi Gmail adresinizi oluşturun"]'
                    
                    if await page.locator(f'xpath={create_gmail_xpath}').count() > 0:
                        print(f"🔍 Profil {profile_number}: 'Kendi Gmail adresinizi oluşturun' butonu bulundu")
                        await page.locator(f'xpath={create_gmail_xpath}').click()
                        await page.wait_for_timeout(3000)
                        
                        # Username alanını doldur - Ultra gerçekçi yazma
                        username_selector = 'input[name="Username"]'
                        try:
                            if await page.locator(username_selector).count() > 0:
                                await ultra_human_typing(page, username_selector, username, profile_number)
                                print(f"✅ Profil {profile_number}: Username yazıldı: {username}")
                            else:
                                print(f"❌ Profil {profile_number}: Username alanı bulunamadı")
                        except Exception as e:
                            print(f"❌ Profil {profile_number}: Username yazma hatası: {e}")
                        
                        await page.wait_for_timeout(random.randint(1000, 2000))
                        
                        # Sonraki butonuna bas (username sayfasından sonra)
                        next_button_selectors_3 = [
                            'button:has-text("Sonraki")',
                            'button[type="submit"]',
                            'button:has-text("Next")',
                            '[data-action="next"]',
                            'button[jsname="LgbsSe"]'
                        ]
                        
                        next_clicked_3 = False
                        for selector in next_button_selectors_3:
                            try:
                                if await page.locator(selector).count() > 0:
                                    print(f"🔍 Profil {profile_number}: Username sonrası 'Sonraki' butonu bulundu")
                                    await page.locator(selector).first.click()
                                    await page.wait_for_timeout(3000)
                                    next_clicked_3 = True
                                    break
                            except:
                                continue
                        
                        if not next_clicked_3:
                            print(f"⚠️ Profil {profile_number}: Username sonrası 'Sonraki' butonu bulunamadı")
                        
                        # Şifre sayfası
                        await page.wait_for_timeout(2000)
                        
                        # Şifre alanını doldur - Güvenli yazma
                        password_selector = 'input[name="Passwd"]'
                        try:
                            if await page.locator(password_selector).count() > 0:
                                element = page.locator(password_selector).first
                                await element.click()
                                await page.wait_for_timeout(random.randint(200, 500))
                                
                                for char in password:
                                    await element.type(char, delay=random.randint(50, 250))
                                
                                print(f"✅ Profil {profile_number}: Şifre yazıldı")
                            else:
                                print(f"❌ Profil {profile_number}: Şifre alanı bulunamadı")
                        except Exception as e:
                            print(f"❌ Profil {profile_number}: Şifre yazma hatası: {e}")
                        
                        await page.wait_for_timeout(random.randint(500, 1000))
                        
                        # Şifre tekrarı alanını doldur - Güvenli yazma
                        password_confirm_selector = 'input[name="PasswdAgain"]'
                        try:
                            if await page.locator(password_confirm_selector).count() > 0:
                                element = page.locator(password_confirm_selector).first
                                await element.click()
                                await page.wait_for_timeout(random.randint(200, 500))
                                
                                for char in password:
                                    await element.type(char, delay=random.randint(50, 250))
                                
                                print(f"✅ Profil {profile_number}: Şifre tekrarı yazıldı")
                            else:
                                print(f"❌ Profil {profile_number}: Şifre tekrarı alanı bulunamadı")
                        except Exception as e:
                            print(f"❌ Profil {profile_number}: Şifre tekrarı yazma hatası: {e}")
                        
                        await page.wait_for_timeout(random.randint(1000, 2000))
                        
                        # Son Sonraki butonuna bas (şifre sayfasından sonra)
                        next_button_selectors_4 = [
                            'button:has-text("Sonraki")',
                            'button[type="submit"]',
                            'button:has-text("Next")',
                            '[data-action="next"]',
                            'button[jsname="LgbsSe"]'
                        ]
                        
                        next_clicked_4 = False
                        for selector in next_button_selectors_4:
                            try:
                                if await page.locator(selector).count() > 0:
                                    print(f"🔍 Profil {profile_number}: Şifre sonrası 'Sonraki' butonu bulundu")
                                    await page.locator(selector).first.click()
                                    await page.wait_for_timeout(3000)
                                    next_clicked_4 = True
                                    break
                            except:
                                continue
                        
                        if not next_clicked_4:
                            print(f"⚠️ Profil {profile_number}: Şifre sonrası 'Sonraki' butonu bulunamadı")
                        
                        # Şifre sonrası sayfayı bekle ve URL kontrolü yap
                        await page.wait_for_timeout(3000)
                        
                        # SMS onay kontrolü
                        current_url = page.url
                        if "mophoneverification" in current_url or "startmtsmsidv" in current_url:
                            print(f"📱 Profil {profile_number}: SMS onay istendi - Bot durduruluyor")
                            print(f"🔗 URL: {current_url}")
                            return
                        
                        # "Hesap oluşturmadan önce bazı bilgileri doğrulayın" kontrolü
                        verification_text_xpath = '//*[text()="Hesap oluşturmadan önce bazı bilgileri doğrulayın"]'
                        if await page.locator(f'xpath={verification_text_xpath}').count() > 0:
                            print(f"✅ Profil {profile_number}: Doğrulama sayfasına ulaşıldı")
                        
                    else:
                        print(f"ℹ️ Profil {profile_number}: 'Kendi Gmail adresinizi oluşturun' butonu bulunamadı, direkt username yazılıyor")
                        
                        # Direkt username alanını ara ve doldur - Güvenli yazma
                        username_selector = 'input[name="Username"]'
                        try:
                            if await page.locator(username_selector).count() > 0:
                                element = page.locator(username_selector).first
                                await element.click()
                                await page.wait_for_timeout(random.randint(200, 500))
                                
                                for char in username:
                                    await element.type(char, delay=random.randint(50, 250))
                                
                                print(f"✅ Profil {profile_number}: Username yazıldı (direkt): {username}")
                                
                                await page.wait_for_timeout(random.randint(1000, 2000))
                                
                                # Sonraki butonuna bas
                                next_button_selectors_direct = [
                                    'button:has-text("Sonraki")',
                                    'button[type="submit"]',
                                    'button:has-text("Next")',
                                    '[data-action="next"]',
                                    'button[jsname="LgbsSe"]'
                                ]
                                
                                next_clicked_direct = False
                                for selector in next_button_selectors_direct:
                                    try:
                                        if await page.locator(selector).count() > 0:
                                            print(f"🔍 Profil {profile_number}: Direkt username sonrası 'Sonraki' butonu bulundu")
                                            await page.locator(selector).first.click()
                                            await page.wait_for_timeout(3000)
                                            next_clicked_direct = True
                                            break
                                    except:
                                        continue
                                
                                if not next_clicked_direct:
                                    print(f"⚠️ Profil {profile_number}: Direkt username sonrası 'Sonraki' butonu bulunamadı")
                                
                                # Şifre sayfası
                                await page.wait_for_timeout(2000)
                                
                                # Şifre alanını doldur - Güvenli yazma (direkt akış)
                                password_selector = 'input[name="Passwd"]'
                                try:
                                    if await page.locator(password_selector).count() > 0:
                                        element = page.locator(password_selector).first
                                        await element.click()
                                        await page.wait_for_timeout(random.randint(200, 500))
                                        
                                        for char in password:
                                            await element.type(char, delay=random.randint(50, 250))
                                        
                                        print(f"✅ Profil {profile_number}: Şifre yazıldı (direkt akış)")
                                    else:
                                        print(f"❌ Profil {profile_number}: Şifre alanı bulunamadı (direkt akış)")
                                except Exception as e:
                                    print(f"❌ Profil {profile_number}: Şifre yazma hatası (direkt akış): {e}")
                                
                                await page.wait_for_timeout(random.randint(500, 1000))
                                
                                # Şifre tekrarı alanını doldur - Güvenli yazma (direkt akış)
                                password_confirm_selector = 'input[name="PasswdAgain"]'
                                try:
                                    if await page.locator(password_confirm_selector).count() > 0:
                                        element = page.locator(password_confirm_selector).first
                                        await element.click()
                                        await page.wait_for_timeout(random.randint(200, 500))
                                        
                                        for char in password:
                                            await element.type(char, delay=random.randint(50, 250))
                                        
                                        print(f"✅ Profil {profile_number}: Şifre tekrarı yazıldı (direkt akış)")
                                    else:
                                        print(f"❌ Profil {profile_number}: Şifre tekrarı alanı bulunamadı (direkt akış)")
                                except Exception as e:
                                    print(f"❌ Profil {profile_number}: Şifre tekrarı yazma hatası (direkt akış): {e}")
                                
                                await page.wait_for_timeout(random.randint(1000, 2000))
                                
                                # Son Sonraki butonuna bas (direkt akış)
                                next_button_selectors_final = [
                                    'button:has-text("Sonraki")',
                                    'button[type="submit"]',
                                    'button:has-text("Next")',
                                    '[data-action="next"]',
                                    'button[jsname="LgbsSe"]'
                                ]
                                
                                next_clicked_final = False
                                for selector in next_button_selectors_final:
                                    try:
                                        if await page.locator(selector).count() > 0:
                                            print(f"🔍 Profil {profile_number}: Direkt akış son 'Sonraki' butonu bulundu")
                                            await page.locator(selector).first.click()
                                            await page.wait_for_timeout(3000)
                                            next_clicked_final = True
                                            break
                                    except:
                                        continue
                                
                                if not next_clicked_final:
                                    print(f"⚠️ Profil {profile_number}: Direkt akış son 'Sonraki' butonu bulunamadı")
                                
                                # SMS onay kontrolü (direkt akış)
                                await page.wait_for_timeout(3000)
                                current_url = page.url
                                if "mophoneverification" in current_url or "startmtsmsidv" in current_url:
                                    print(f"📱 Profil {profile_number}: SMS onay istendi (direkt akış) - Bot durduruluyor")
                                    print(f"🔗 URL: {current_url}")
                                    return
                                
                                # "Hesap oluşturmadan önce bazı bilgileri doğrulayın" kontrolü (direkt akış)
                                verification_text_xpath = '//*[text()="Hesap oluşturmadan önce bazı bilgileri doğrulayın"]'
                                if await page.locator(f'xpath={verification_text_xpath}').count() > 0:
                                    print(f"✅ Profil {profile_number}: Doğrulama sayfasına ulaşıldı (direkt akış)")
                                
                            else:
                                print(f"❌ Profil {profile_number}: Username alanı bulunamadı (direkt akış)")
                        except Exception as e:
                            print(f"❌ Profil {profile_number}: Direkt username yazma hatası: {e}")
                        
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Gmail oluşturma akışı hatası: {e}")
                
                print(f"🎯 Profil {profile_number}: Gmail hesap oluşturma tamamlandı - Browser açık bırakılıyor!")
                print(f"📋 Profil {profile_number}: Kullanıcı Bilgileri:")
                print(f"   Ad: {name}")
                print(f"   Soyad: {surname}")
                print(f"   Username: {username}")
                print(f"   Password: {password}")
                print(f"   Doğum Tarihi: {birth_day}/{birth_month}/{birth_year}")
                print(f"   Cinsiyet: Kadın")
                
            except Exception as e:
                print(f"❌ Profil {profile_number}: Hesap oluşturma hatası: {e}")
            
        except Exception as e:
            print(f"❌ Profil {profile_number}: Playwright hatası: {e}")

async def playwright_gmail_login_page(port: int, profile_number: int):
    """Playwright ile Gmail hesap oluşturma sayfasına gider"""
    await create_gmail_account(port, profile_number)

async def run_single_profile(api_token: str, profile_number: int):
    """Tek bir profile için tüm işlemleri yapar"""
    
    print(f"\n{'='*20} PROFİL {profile_number} BAŞLATIYOR {'='*20}")
    
    # 1. Profile oluştur
    profile_id = await create_dolphin_profile(api_token, profile_number)
    if not profile_id:
        print(f"❌ Profil {profile_number}: Oluşturulamadı")
        return
    
    # 2. Random cookie import et (profile oluşturulduktan sonra)
    cookie_imported = import_random_cookie_to_profile(profile_id, profile_number)
    if not cookie_imported:
        print(f"⚠️ Profil {profile_number}: Cookie import başarısız, devam ediliyor...")
    
    # 3. Profile'ı başlat
    port = await start_dolphin_profile(profile_id, api_token, profile_number)
    if not port:
        print(f"❌ Profil {profile_number}: Başlatılamadı")
        return
    
    try:
        # 4. Playwright ile Gmail login sayfasına git
        await playwright_gmail_login_page(port, profile_number)
        
        print(f"✅ Profil {profile_number}: İşlem tamamlandı - Browser AÇIK bırakıldı!")
        
    except Exception as e:
        print(f"❌ Profil {profile_number}: Genel hata: {e}")
        # Hata durumunda profile'ı durdur
        await stop_dolphin_profile(profile_id, profile_number)

async def main():
    """Kullanıcının belirlediği sayıda profili eş zamanlı çalıştırır"""
    
    API_TOKEN = 'YOUR_DOLPHIN_API_TOKEN'
    
    print("=" * 80)
    print("🎯 Hedef: Gmail hesap oluşturma sayfasını açmak ve otomatik doldurma")
    print("=" * 80)
    
    # Kullanıcıdan kaç profil çalıştıracağını sor
    while True:
        try:
            profile_count = int(input("\n� Kaç profil çalıştırmak istiyorsunuz? (1-20): "))
            if 1 <= profile_count <= 20:
                break
            else:
                print("❌ Lütfen 1-20 arasında bir sayı girin!")
        except ValueError:
            print("❌ Lütfen geçerli bir sayı girin!")
    
    print(f"\n✅ {profile_count} profil eş zamanlı başlatılacak...")
    
    # Belirlenen sayıda profili eş zamanlı çalıştır
    tasks = []
    for i in range(1, profile_count + 1):
        task = run_single_profile(API_TOKEN, i)
        tasks.append(task)
    
    # Tüm profilleri paralel çalıştır
    print(f"\n🚀 {profile_count} profil eş zamanlı başlatılıyor...")
    await asyncio.gather(*tasks)
    
    print("\n" + "=" * 80)
    print(f"🎉 TÜM {profile_count} PROFİL GMAIL LOGIN SAYFASINDA HAZIR!")
    print("💡 Browser'lar açık bırakıldı - Manuel login yapabilirsiniz!")
    print("=" * 80)

if __name__ == '__main__':
    # Kullanıcının belirlediği sayıda profili eş zamanlı çalıştır
    asyncio.run(main())
