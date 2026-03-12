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

def wait_for_user_input(step_name: str, profile_number: int):
    """Kullanıcıdan '1' girişini bekler"""
    print(f"\n⏳ Profil {profile_number}: {step_name}")
    print(f"📝 Lütfen gerekli bilgileri manuel olarak girin")
    print(f"✅ Tamamladıktan sonra '1' yazıp Enter'a basın...")
    
    while True:
        user_input = input(f"Profil {profile_number} için '1' girin: ").strip()
        if user_input == "1":
            print(f"✅ Profil {profile_number}: Devam ediliyor...")
            break
        else:
            print(f"❌ Lütfen sadece '1' girin!")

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

async def create_gmail_account_manual(port: int, profile_number: int):
    """Gmail hesap oluşturma işlemi - Manuel giriş ile"""
    
    print(f"\n🎭 Profil {profile_number}: Gmail hesap oluşturma başlıyor (Manuel Mod)...")
    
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
            
            # Önce "Başka bir hesap kullan" butonunu kontrol et ve tıkla (varsa)
            try:
                another_account_selectors = [
                    'text="Başka bir hesap kullan"',
                    'button:has-text("Başka bir hesap kullan")',
                    'span:has-text("Başka bir hesap kullan")',
                    '[data-action="addaccount"]',
                    'a:has-text("Başka bir hesap kullan")'
                ]
                
                another_account_clicked = False
                for selector in another_account_selectors:
                    try:
                        if await page.locator(selector).count() > 0:
                            print(f"🔍 Profil {profile_number}: 'Başka bir hesap kullan' butonu bulundu")
                            await human_like_click(page, selector, profile_number)
                            await page.wait_for_timeout(3000)
                            another_account_clicked = True
                            break
                    except:
                        continue
                
                if another_account_clicked:
                    print(f"✅ Profil {profile_number}: 'Başka bir hesap kullan' butonuna tıklandı")
                    # Sayfanın yüklenmesini bekle
                    await page.wait_for_load_state("networkidle", timeout=10000)
                else:
                    print(f"ℹ️ Profil {profile_number}: 'Başka bir hesap kullan' butonu bulunamadı, direkt 'Hesap oluşturun' aranıyor")
                
            except Exception as e:
                print(f"ℹ️ Profil {profile_number}: 'Başka bir hesap kullan' kontrolü hatası: {e}")
            
            # Şimdi "Hesap oluşturun" butonunu ara ve tıkla
            try:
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
                
                # Kullanıcıdan ad ve soyad girmesini bekle
                wait_for_user_input("Ad ve Soyad alanlarını doldurun", profile_number)
                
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
                
                # Kullanıcıdan doğum tarihi ve cinsiyet girmesini bekle
                wait_for_user_input("Doğum tarihi (gün, ay, yıl) ve cinsiyet seçin", profile_number)
                
                # İkinci "Sonraki" butonunu ara ve tıkla
                next_clicked_2 = False
                for selector in next_button_selectors:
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
                        
                        # Kullanıcıdan username girmesini bekle
                        wait_for_user_input("Username (kullanıcı adı) girin", profile_number)
                        
                        # Sonraki butonuna bas (username sayfasından sonra)
                        next_clicked_3 = False
                        for selector in next_button_selectors:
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
                        
                        # Kullanıcıdan şifre girmesini bekle
                        wait_for_user_input("Şifre ve şifre tekrarı girin", profile_number)
                        
                        # Son Sonraki butonuna bas (şifre sayfasından sonra)
                        next_clicked_4 = False
                        for selector in next_button_selectors:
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
                            print(f"📱 Profil {profile_number}: SMS onay istendi")
                            print(f"🔗 URL: {current_url}")
                            wait_for_user_input("SMS onay kodunu girin (varsa)", profile_number)
                        
                        # "Hesap oluşturmadan önce bazı bilgileri doğrulayın" kontrolü
                        verification_text_xpath = '//*[text()="Hesap oluşturmadan önce bazı bilgileri doğrulayın"]'
                        if await page.locator(f'xpath={verification_text_xpath}').count() > 0:
                            print(f"✅ Profil {profile_number}: Doğrulama sayfasına ulaşıldı")
                        
                    else:
                        print(f"ℹ️ Profil {profile_number}: 'Kendi Gmail adresinizi oluşturun' butonu bulunamadı, direkt username yazılıyor")
                        
                        # Kullanıcıdan username girmesini bekle (direkt akış)
                        wait_for_user_input("Username (kullanıcı adı) girin", profile_number)
                        
                        # Sonraki butonuna bas
                        next_clicked_direct = False
                        for selector in next_button_selectors:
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
                        
                        # Kullanıcıdan şifre girmesini bekle (direkt akış)
                        wait_for_user_input("Şifre ve şifre tekrarı girin", profile_number)
                        
                        # Son Sonraki butonuna bas (direkt akış)
                        next_clicked_final = False
                        for selector in next_button_selectors:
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
                            print(f"📱 Profil {profile_number}: SMS onay istendi (direkt akış)")
                            print(f"🔗 URL: {current_url}")
                            wait_for_user_input("SMS onay kodunu girin (varsa)", profile_number)
                        
                        # "Hesap oluşturmadan önce bazı bilgileri doğrulayın" kontrolü (direkt akış)
                        verification_text_xpath = '//*[text()="Hesap oluşturmadan önce bazı bilgileri doğrulayın"]'
                        if await page.locator(f'xpath={verification_text_xpath}').count() > 0:
                            print(f"✅ Profil {profile_number}: Doğrulama sayfasına ulaşıldı (direkt akış)")
                        
                except Exception as e:
                    print(f"❌ Profil {profile_number}: Gmail oluşturma akışı hatası: {e}")
                
                print(f"🎯 Profil {profile_number}: Gmail hesap oluşturma tamamlandı - Browser açık bırakılıyor!")
                print(f"📋 Profil {profile_number}: Manuel mod - Tüm bilgiler kullanıcı tarafından girildi")
                
            except Exception as e:
                print(f"❌ Profil {profile_number}: Hesap oluşturma hatası: {e}")
            
        except Exception as e:
            print(f"❌ Profil {profile_number}: Playwright hatası: {e}")

async def run_single_profile_manual(api_token: str, profile_number: int):
    """Tek bir profile için tüm işlemleri yapar (Manuel Mod)"""
    
    print(f"\n{'='*20} PROFİL {profile_number} BAŞLATIYOR (MANUEL MOD) {'='*20}")
    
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
        # 4. Playwright ile Gmail login sayfasına git (Manuel Mod)
        await create_gmail_account_manual(port, profile_number)
        
        print(f"✅ Profil {profile_number}: İşlem tamamlandı - Browser AÇIK bırakıldı!")
        
    except Exception as e:
        print(f"❌ Profil {profile_number}: Genel hata: {e}")
        # Hata durumunda profile'ı durdur
        await stop_dolphin_profile(profile_id, profile_number)

async def main():
    """Manuel mod - Kullanıcı bilgileri girer, bot sadece tıklar"""
    
    API_TOKEN = 'YOUR_DOLPHIN_API_TOKEN'
    
    print("=" * 80)
    print("🎯 MANUEL MOD: Siz bilgileri gireceksiniz, bot sadece butonlara tıklayacak")
    print("📝 Her adımda size ne yapmanız gerektiği söylenecek")
    print("✅ Tamamladıktan sonra '1' yazıp Enter'a basın")
    print("=" * 80)
    
    # Kullanıcıdan kaç profil çalıştıracağını sor
    while True:
        try:
            profile_count = int(input("\n🔢 Kaç profil çalıştırmak istiyorsunuz? (1-5): "))
            if 1 <= profile_count <= 5:
                break
            else:
                print("❌ Manuel modda maksimum 5 profil çalıştırabilirsiniz!")
        except ValueError:
            print("❌ Lütfen geçerli bir sayı girin!")
    
    print(f"\n✅ {profile_count} profil manuel modda başlatılacak...")
    print(f"📋 Her profil için ayrı ayrı bilgi girmeniz gerekecek")
    
    # Profilleri sırayla çalıştır (manuel modda paralel değil)
    for i in range(1, profile_count + 1):
        print(f"\n🔄 Profil {i}/{profile_count} başlatılıyor...")
        await run_single_profile_manual(API_TOKEN, i)
        
        if i < profile_count:
            print(f"\n⏳ Profil {i} tamamlandı. Sonraki profile geçmek için '1' yazın...")
            while True:
                user_input = input("Sonraki profile geçmek için '1' girin: ").strip()
                if user_input == "1":
                    break
                else:
                    print("❌ Lütfen sadece '1' girin!")
    
    print("\n" + "=" * 80)
    print(f"🎉 TÜM {profile_count} PROFİL MANUEL MODDA TAMAMLANDI!")
    print("💡 Browser'lar açık bırakıldı - İşlemlerinize devam edebilirsiniz!")
    print("=" * 80)

if __name__ == '__main__':
    # Manuel mod - Kullanıcı bilgileri girer, bot sadece tıklar
    asyncio.run(main())
