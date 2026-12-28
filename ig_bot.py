import time
import random
from playwright.sync_api import sync_playwright

def run_instagram_bot(username, password, target_user):
    with sync_playwright() as p:
        # Launch browser in non-headless mode if you want to see it, 
        # or headless=True for background execution.
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        try:
            print("[*] Membuka Instagram...")
            page.goto("https://www.instagram.com/accounts/login/", timeout=60000)
            
            # Tunggu halaman login termuat
            page.wait_for_selector("input[name='username']", timeout=10000)
            
            print("[*] Mengisi kredensial...")
            page.fill("input[name='username']", username)
            page.fill("input[name='password']", password)
            
            # Klik tombol login
            page.click("button[type='submit']")
            
            # Tunggu setelah login (bisa muncul save info / notifikasi)
            print("[*] Menunggu proses autentikasi...")
            time.sleep(5)
            
            # Cek apakah ada popup "Save Info" atau "Not Now"
            try:
                not_now_btn = page.locator("text=Not Now")
                if not_now_btn.is_visible(timeout=5000):
                    not_now_btn.click()
                    print("[*] Melewati popup 'Save Info'")
            except Exception:
                pass

            # Cek popup notifikasi
            try:
                notif_btn = page.locator("text=Not Now")
                if notif_btn.is_visible(timeout=5000):
                    notif_btn.click()
                    print("[*] Melewati popup 'Notifications'")
            except Exception:
                pass

            print(f"[*] Navigasi ke profil target: {target_user}")
            page.goto(f"https://www.instagram.com/{target_user}/", timeout=60000)
            time.sleep(3)
            
            # Mencari tombol Follow
            print("[*] Mencari tombol Follow...")
            follow_button = page.locator("button:has-text('Follow')").first
            
            if follow_button.is_visible(timeout=5000):
                # Random delay untuk menyerupai manusia
                delay = random.uniform(3, 6)
                print(f"[*] Menunggu jeda acak selama {delay:.2f} detik...")
                time.sleep(delay)
                
                follow_button.click()
                print(f"[+] Berhasil mengklik tombol Follow untuk {target_user}!")
                time.sleep(3)
            else:
                print("[-] Tombol Follow tidak ditemukan atau sudah di-follow.")

        except Exception as e:
            print(f"[-] Terjadi kesalahan: {e}")
            # Ambil screenshot jika gagal
            page.screenshot(path="error_screenshot.png")
            print("[*] Screenshot kegagalan disimpan sebagai error_screenshot.png")
            
        finally:
            browser.close()
            print("[*] Sesi selesai dan browser ditutup.")

if __name__ == "__main__":
    # Contoh penggunaan (ganti dengan kredensial uji coba / dummy Anda)
    # Peringatan: Jangan gunakan akun utama!
    print("=== Skrip Eksperimen Otomatisasi Instagram ===")
    u = input("Masukkan Username Instagram: ")
    pw = input("Masukkan Password Instagram: ")
    target = input("Masukkan Username Target (misal: instagram): ")
    
    run_instagram_bot(u, pw, target)
