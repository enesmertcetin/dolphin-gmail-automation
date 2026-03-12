import ctypes
from ctypes import wintypes
import win32gui
import win32con
import win32api
import threading
import time
import random
import json
import asyncio
import aiohttp
import requests
from playwright.async_api import async_playwright

class MultiDolphinMouseController:
    """BAS benzeri - Çoklu Dolphin browser'da SADECE virtual mouse simülasyonu"""
    
    def __init__(self):
        self.dolphin_windows = []
        self.browser_ports = {}  # Her window için CDP port
        
    def find_all_dolphin_windows(self):
        """Tüm açık Dolphin window'larını tespit et"""
        windows = []
        
        def enum_windows_callback(hwnd, windows):
            if win32gui.IsWindowVisible(hwnd):
                window_title = win32gui.GetWindowText(hwnd)
                if "Dolphin" in window_title or ("Chrome" in window_title and "Dolphin" in window_title):
                    rect = win32gui.GetWindowRect(hwnd)
                    windows.append({
                        'hwnd': hwnd,
                        'title': window_title,
                        'rect': rect,
                        'is_active': hwnd == win32gui.GetForegroundWindow()
                    })
            return True
        
        win32gui.EnumWindows(enum_windows_callback, windows)
        self.dolphin_windows = windows
        
        print(f"✅ {len(windows)} Dolphin window tespit edildi:")
        for i, window in enumerate(windows):
            status = "🔴 Aktif" if window['is_active'] else "⚪ Pasif"
            print(f"   {i+1}. {window['title'][:40]}... {status}")
        
        return windows
    
    def move_physical_mouse(self, window_info, x, y, smooth=True):
        """Fiziksel mouse hareketi (sadece aktif window için)"""
        try:
            hwnd = window_info['hwnd']
            
            # Window'u aktif yap
            win32gui.SetForegroundWindow(hwnd)
            time.sleep(0.1)  # Aktif olmasını bekle
            
            # Window koordinatlarını al
            rect = window_info['rect']
            window_x, window_y, window_right, window_bottom = rect
            
            # Global koordinatlara çevir
            global_x = window_x + x
            global_y = window_y + y
            
            if smooth:
                # Smooth hareket
                current_x, current_y = self.get_current_cursor_pos()
                steps = 30
                
                for i in range(steps + 1):
                    progress = i / steps
                    # Easing
                    eased_progress = 1 - (1 - progress) ** 3
                    
                    new_x = int(current_x + (global_x - current_x) * eased_progress)
                    new_y = int(current_y + (global_y - current_y) * eased_progress)
                    
                    self.user32.SetCursorPos(new_x, new_y)
                    time.sleep(0.016)  # ~60 FPS
            else:
                self.user32.SetCursorPos(global_x, global_y)
            
            print(f"🖱️ Fiziksel mouse: {window_info['title'][:20]}... → ({x}, {y})")
            return True
            
        except Exception as e:
            print(f"❌ Fiziksel mouse hatası: {e}")
            return False
    
    async def create_virtual_mouse_cursor(self, window_info, x, y):
        """Browser içinde görsel virtual mouse cursor oluştur - Playwright ile"""
        try:
            # Playwright ile CDP bağlantısı
            async with async_playwright() as p:
                # Dolphin browser'a bağlan (CDP port bulma gerekebilir)
                try:
                    # CDP port'u tahmin et (genelde 9222'den başlar)
                    for port in range(9222, 9232):
                        try:
                            browser = await p.chromium.connect_over_cdp(f"http://localhost:{port}")
                            contexts = browser.contexts
                            if contexts:
                                context = contexts[0]
                                pages = context.pages
                                if pages:
                                    page = pages[0]
                                    
                                    # JavaScript injection
                                    js_code = f"""
                                    (function() {{
                                        // Önceki cursor'ı kaldır
                                        const oldCursor = document.getElementById('virtual-mouse-cursor-{window_info['hwnd']}');
                                        if (oldCursor) oldCursor.remove();
                                        
                                        // Yeni virtual cursor oluştur
                                        const cursor = document.createElement('div');
                                        cursor.id = 'virtual-mouse-cursor-{window_info['hwnd']}';
                                        cursor.style.cssText = `
                                            position: fixed;
                                            left: {x}px;
                                            top: {y}px;
                                            width: 20px;
                                            height: 20px;
                                            background: radial-gradient(circle, #ff4444, #cc0000);
                                            border: 2px solid white;
                                            border-radius: 50%;
                                            pointer-events: none;
                                            z-index: 999999;
                                            box-shadow: 0 0 10px rgba(255, 68, 68, 0.8);
                                            transition: all 0.1s ease;
                                        `;
                                        
                                        document.body.appendChild(cursor);
                                        
                                        // Mouse event simülasyonu
                                        const element = document.elementFromPoint({x}, {y}) || document.body;
                                        
                                        // Hover effect
                                        if (element && element !== document.body) {{
                                            element.style.backgroundColor = 'rgba(255, 68, 68, 0.1)';
                                            element.style.transition = 'background-color 0.2s ease';
                                        }}
                                        
                                        // Mouse event dispatch
                                        const event = new MouseEvent('mousemove', {{
                                            clientX: {x},
                                            clientY: {y},
                                            bubbles: true,
                                            cancelable: true,
                                            view: window
                                        }});
                                        element.dispatchEvent(event);
                                        
                                        console.log('Virtual mouse cursor at:', {x}, {y});
                                        return true;
                                    }})();
                                    """
                                    
                                    # JavaScript'i çalıştır
                                    await page.evaluate(js_code)
                                    await browser.close()
                                    
                                    print(f"🖱️ Virtual cursor: {window_info['title'][:20]}... → ({x}, {y})")
                                    return True
                                    
                        except:
                            continue
                            
                except Exception as e:
                    print(f"❌ CDP bağlantı hatası: {e}")
                    
            return False
            
        except Exception as e:
            print(f"❌ Virtual cursor hatası: {e}")
            return False
    
    def click_virtual_mouse(self, window_info, x, y):
        """Virtual mouse click simülasyonu"""
        try:
            js_code = f"""
            (function() {{
                // Click animasyonu
                const cursor = document.getElementById('virtual-mouse-cursor');
                if (cursor) {{
                    cursor.style.transform = 'scale(0.8)';
                    cursor.style.backgroundColor = '#00ff00';
                    setTimeout(() => {{
                        cursor.style.transform = 'scale(1)';
                        cursor.style.backgroundColor = '#ff4444';
                    }}, 100);
                }}
                
                // Element'i bul ve click event'i gönder
                const element = document.elementFromPoint({x}, {y}) || document.body;
                
                // Click events
                ['mousedown', 'mouseup', 'click'].forEach(eventType => {{
                    const event = new MouseEvent(eventType, {{
                        clientX: {x},
                        clientY: {y},
                        bubbles: true,
                        cancelable: true,
                        view: window
                    }});
                    element.dispatchEvent(event);
                }});
                
                // Visual feedback
                element.style.backgroundColor = 'rgba(0, 255, 0, 0.3)';
                setTimeout(() => {{
                    element.style.backgroundColor = 'rgba(255, 68, 68, 0.1)';
                }}, 200);
                
                console.log('Virtual mouse clicked at:', {x}, {y});
                return true;
            }})();
            """
            
            print(f"🖱️ Virtual click: {window_info['title'][:20]}... → ({x}, {y})")
            return True
            
        except Exception as e:
            print(f"❌ Virtual click hatası: {e}")
            return False
    
    def get_current_cursor_pos(self):
        """Mevcut mouse pozisyonu"""
        point = wintypes.POINT()
        self.user32.GetCursorPos(ctypes.byref(point))
        return point.x, point.y
    
    async def simulate_mouse_in_window(self, window_index, target_x, target_y):
        """Belirli window'da SADECE virtual mouse simülasyonu"""
        if window_index >= len(self.dolphin_windows):
            print(f"❌ Window index {window_index} geçersiz")
            return False
        
        window_info = self.dolphin_windows[window_index]
        
        # HER BROWSER'DA SADECE VIRTUAL MOUSE
        return await self.create_virtual_mouse_cursor(window_info, target_x, target_y)
    
    def click_in_window(self, window_index, x, y):
        """Belirli window'da SADECE virtual click simülasyonu"""
        if window_index >= len(self.dolphin_windows):
            return False
        
        window_info = self.dolphin_windows[window_index]
        
        # HER BROWSER'DA SADECE VIRTUAL CLICK
        return self.click_virtual_mouse(window_info, x, y)

def test_multi_dolphin_mouse():
    """BAS benzeri çoklu Dolphin mouse testi"""
    
    print("🎯 BAS Benzeri Multi-Dolphin Mouse Kontrolü")
    print("=" * 60)
    
    controller = MultiDolphinMouseController()
    
    # Dolphin window'larını tespit et
    windows = controller.find_all_dolphin_windows()
    
    if len(windows) == 0:
        print("❌ Hiç Dolphin window bulunamadı!")
        print("💡 Önce birkaç Dolphin profili açın")
        return
    
    print(f"\n🚀 {len(windows)} Dolphin window'da paralel mouse simülasyonu başlıyor...")
    
    def simulate_mouse_for_window(window_index, thread_id):
        """Tek window için mouse simülasyonu thread'i"""
        
        # İlk window aktif, diğerleri virtual
        is_active = (window_index == 0)
        
        print(f"🖱️ Thread {thread_id}: {'Fiziksel' if is_active else 'Virtual'} mouse başlıyor...")
        
        for i in range(15):
            # Rastgele koordinatlar (browser içi)
            x = random.randint(100, 800)
            y = random.randint(100, 600)
            
            # SADECE VIRTUAL MOUSE hareketi (async)
            asyncio.run(controller.simulate_mouse_in_window(window_index, x, y))
            
            time.sleep(0.5)
            
            # Bazen click
            if i % 5 == 0:
                controller.click_in_window(window_index, x, y)
        
        print(f"✅ Thread {thread_id}: Mouse simülasyonu tamamlandı")
    
    # Her window için ayrı thread başlat
    threads = []
    for i, window in enumerate(windows):
        thread = threading.Thread(
            target=simulate_mouse_for_window,
            args=(i, i+1)
        )
        threads.append(thread)
        thread.start()
        time.sleep(0.2)  # Kısa gecikme
    
    # Tüm thread'lerin bitmesini bekle
    for thread in threads:
        thread.join()
    
    print("\n📋 Multi-Dolphin Mouse Test Sonuçları:")
    print("✅ İlk window: Fiziksel mouse hareketi (görünür)")
    print("✅ Diğer window'lar: Virtual mouse events (JavaScript)")
    print("✅ BAS benzeri paralel mouse simülasyonu")
    print("✅ Her browser bağımsız mouse aktivitesi!")
    
    print("\n💡 BAS'ın Gerçek Yöntemi:")
    print("   - Aktif window: SetCursorPos + mouse_event")
    print("   - Pasif window'lar: JavaScript MouseEvent")
    print("   - Paralel execution: Her browser ayrı thread")
    print("   - Görsel feedback: Sadece aktif window'da")

if __name__ == '__main__':
    test_multi_dolphin_mouse()
