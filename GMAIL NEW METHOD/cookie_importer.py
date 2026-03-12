import json
import random
import requests
import os
import glob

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

def import_cookie_to_profile(profile_id, cookies_data):
    """Belirtilen profile ID'ye cookie'leri import eder"""
    
    if not cookies_data:
        print("❌ Import edilecek cookie verisi yok!")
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
            print(f"✅ Profil {profile_id}: Cookie import başarılı!")
            print(f"📋 Response: {result}")
            return True
        else:
            print(f"❌ Profil {profile_id}: Cookie import hatası - HTTP {response.status_code}")
            print(f"📋 Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Profil {profile_id}: Cookie import request hatası: {e}")
        return False

def import_random_cookie_to_profile(profile_id):
    """Rastgele cookie seçip belirtilen profile'a import eder"""
    
    print(f"\n🍪 Profil {profile_id}: Random cookie import işlemi başlıyor...")
    
    # Random cookie seç
    cookie_data = get_random_cookie()
    
    if not cookie_data:
        return False
    
    # Cookie'yi profile'a import et
    success = import_cookie_to_profile(profile_id, cookie_data)
    
    if success:
        print(f"🎉 Profil {profile_id}: Random cookie import tamamlandı!")
    else:
        print(f"❌ Profil {profile_id}: Random cookie import başarısız!")
    
    return success

def import_cookies_to_multiple_profiles(profile_ids):
    """Birden fazla profile'a random cookie'ler import eder"""
    
    print(f"\n🚀 {len(profile_ids)} profile'a random cookie import işlemi başlıyor...")
    
    success_count = 0
    
    for profile_id in profile_ids:
        if import_random_cookie_to_profile(profile_id):
            success_count += 1
    
    print(f"\n📊 Cookie Import Sonuçları:")
    print(f"✅ Başarılı: {success_count}/{len(profile_ids)}")
    print(f"❌ Başarısız: {len(profile_ids) - success_count}/{len(profile_ids)}")
    
    return success_count

def test_cookie_import():
    """Test amaçlı cookie import fonksiyonu"""
    
    print("🧪 Cookie Import Test Başlıyor...")
    
    # Test için örnek profile ID (gerçek bir profile ID kullanın)
    test_profile_id = 1  # Bu değeri gerçek profile ID ile değiştirin
    
    # Random cookie import test et
    success = import_random_cookie_to_profile(test_profile_id)
    
    if success:
        print("✅ Test başarılı!")
    else:
        print("❌ Test başarısız!")

if __name__ == '__main__':
    # Test çalıştır
    test_cookie_import()
    
    # Örnek kullanım:
    # Tek profile'a cookie import
    # import_random_cookie_to_profile(123)
    
    # Birden fazla profile'a cookie import
    # profile_list = [123, 124, 125, 126]
    # import_cookies_to_multiple_profiles(profile_list)
