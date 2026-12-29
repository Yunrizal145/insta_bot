import time
import random
import re
import imaplib
import email
import urllib.request
from playwright.sync_api import sync_playwright

# --- KONFIGURASI PROXY ---
# Masukkan proxy dalam format: http://username:password@ip:port atau http://ip:port
PROXIES = [] 
ACCOUNT_COUNT = 0
ROTATION_LIMIT = 3
PROXY_FILE = "proxies.txt"
GITHUB_PROXY_URL = "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/all-proxies.txt"

def update_proxies_from_github():
    """Mengambil daftar proxy gratis dari GitHub iplocate dan menyimpannya ke proxies.txt"""
    print(f"[*] Mengambil proxy terbaru dari: {GITHUB_PROXY_URL}")
    try:
        with urllib.request.urlopen(GITHUB_PROXY_URL) as response:
            content = response.read().decode('utf-8')
            proxies = [line.strip() for line in content.split('\n') if line.strip()]
            
            if proxies:
                with open(PROXY_FILE, "w") as f:
                    f.write('\n'.join(proxies))
                print(f"[+] Berhasil memperbarui {len(proxies)} proxy ke {PROXY_FILE}.")
                return proxies
            else:
                print("[-] Tidak ada proxy ditemukan di URL tersebut.")
    except Exception as e:
        print(f"[!] Gagal mengambil proxy dari GitHub: {e}")
    return []

def load_proxies(file_path=PROXY_FILE):
    global PROXIES
    try:
        with open(file_path, "r") as f:
            PROXIES = [line.strip() for line in f if line.strip()]
        if PROXIES:
            print(f"[*] Berhasil memuat {len(PROXIES)} proxy dari file lokal.")
        else:
            print("[!] File proxies.txt kosong. Mencoba update dari GitHub...")
            PROXIES = update_proxies_from_github()
    except FileNotFoundError:
        print("[!] File proxies.txt tidak ditemukan. Mencoba update dari GitHub...")
        PROXIES = update_proxies_from_github()

def get_proxy():
    global ACCOUNT_COUNT, PROXIES
    if not PROXIES:
        return None
    
    # Rotasi IP setiap ROTATION_LIMIT akun (3 akun)
    proxy_index = (ACCOUNT_COUNT // ROTATION_LIMIT) % len(PROXIES)
    return PROXIES[proxy_index]

# --- GMAIL IMAP OTP ---
def get_instagram_otp(email_user, email_pass):
    """Membaca kode verifikasi Instagram dari Gmail via IMAP"""
    print("[*] Menghubungkan ke Gmail untuk mengambil OTP...")
    try:
        # Menunggu agar email sampai (jeda 15-30 detik biasanya ideal)
        time.sleep(15)
        
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(email_user, email_pass)
        mail.select("inbox")
        
        # Cari email dari Instagram
        status, messages = mail.search(None, '(FROM "no-reply@mail.instagram.com")')
        
        if status == 'OK':
            mail_ids = messages[0].split()
            if not mail_ids:
                print("[-] Tidak ada email dari Instagram ditemukan.")
                return None
            
            # Ambil email terbaru
            latest_id = mail_ids[-1]
            status, data = mail.fetch(latest_id, "(RFC822)")
            
            for response_part in data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode()
                    else:
                        body = msg.get_payload(decode=True).decode()
                    
                    # Regex untuk mencari 6 digit angka OTP
                    otp = re.search(r"(\d{6})", body)
                    if otp:
                        print(f"[+] Kode OTP ditemukan: {otp.group(1)}")
                        return otp.group(1)
        
        mail.logout()
    except Exception as e:
        print(f"[-] Error mengambil OTP: {e}")
    return None

# --- FLOW 1: LOGIN & FOLLOW ---
def run_login_follow(username, password, target_user):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        try:
            print("[*] Membuka Instagram...")
            page.goto("https://www.instagram.com/accounts/login/", timeout=60000)
            page.wait_for_selector("input[name='username']", timeout=10000)
            
            print("[*] Mengisi kredensial...")
            page.fill("input[name='username']", username)
            page.fill("input[name='password']", password)
            page.click("button[type='submit']")
            
            time.sleep(5)
            
            # Handle popups
            for _ in range(2):
                try:
                    not_now = page.locator("text=Not Now").first
                    if not_now.is_visible(timeout=3000):
                        not_now.click()
                except: pass

            print(f"[*] Navigasi ke profil: {target_user}")
            page.goto(f"https://www.instagram.com/{target_user}/", timeout=60000)
            time.sleep(3)
            
            follow_button = page.locator("button:has-text('Follow')").first
            if follow_button.is_visible(timeout=5000):
                time.sleep(random.uniform(2, 5))
                follow_button.click()
                print(f"[+] Berhasil follow {target_user}!")
            else:
                print("[-] Tombol Follow tidak ditemukan.")

        except Exception as e:
            print(f"[-] Error: {e}")
            page.screenshot(path="login_error.png")
        finally:
            browser.close()

# --- FLOW 2: CREATE ACCOUNT ---
def create_instagram_account(email_user, email_pass, ig_password, full_name, ig_username):
    global ACCOUNT_COUNT
    
    proxy_str = get_proxy()
    proxy_config = None
    if proxy_str:
        print(f"[*] Menggunakan Proxy: {proxy_str}")
        proxy_config = {"server": proxy_str}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, proxy=proxy_config)
        context = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = context
        
        try:
            print("[*] Membuka pendaftaran Instagram...")
            page.goto("https://www.instagram.com/accounts/emailsignup/", timeout=60000)
            
            # Isi form pendaftaran
            page.wait_for_selector("input[name='emailOrPhone']", timeout=15000)
            page.fill("input[name='emailOrPhone']", email_user)
            page.fill("input[name='fullName']", full_name)
            page.fill("input[name='username']", ig_username)
            page.fill("input[name='password']", ig_password)
            
            time.sleep(2)
            page.click("button[type='submit']")
            
            # Form Tanggal Lahir (sering muncul)
            try:
                page.wait_for_selector("select[title='Month']", timeout=10000)
                # Pilih acak (misal Januari, tgl 1, thn 1995)
                page.select_option("select[title='Month']", "1")
                page.select_option("select[title='Day']", "1")
                page.select_option("select[title='Year']", "1995")
                page.click("button:has-text('Next')")
                print("[*] Mengisi tanggal lahir...")
            except: pass
            
            # Tunggu form OTP
            print("[*] Menunggu halaman verifikasi OTP...")
            page.wait_for_selector("input[name='email_confirmation_code']", timeout=30000)
            
            # Ambil OTP dari Gmail
            otp_code = get_instagram_otp(email_user, email_pass)
            
            if otp_code:
                page.fill("input[name='email_confirmation_code']", otp_code)
                page.click("button[type='submit']")
                print("[+] OTP dimasukkan. Memproses pendaftaran...")
                time.sleep(10)
                
                # Selesai
                print(f"[SUCCESS] Akun {ig_username} berhasil didaftarkan!")
                ACCOUNT_COUNT += 1
            else:
                print("[-] Gagal mendapatkan kode OTP.")

        except Exception as e:
            print(f"[-] Gagal create akun: {e}")
            page.screenshot(path="create_error.png")
        finally:
            browser.close()

# --- MAIN MENU ---
if __name__ == "__main__":
    load_proxies() # Load proxies.txt if exists
    
    while True:
        print("\n" + "="*30)
        print("   INSTA BOT ULTIMATE MENU   ")
        print("="*30)
        print("1. Login & Follow Instagram")
        print("2. Create Instagram Account")
        print("3. Update Proxies from GitHub")
        print("0. Keluar")
        
        choice = input("\nPilih menu (0-3): ")
        
        if choice == "1":
            u = input("Username IG: ")
            p = input("Password IG: ")
            t = input("Target Username: ")
            run_login_follow(u, p, t)
        
        elif choice == "2":
            print("\n--- Setup Create Account ---")
            gm_user = input("Gmail Email: ")
            gm_pass = input("Gmail App Password: ")
            ig_pw = input("Set Password IG Baru: ")
            f_name = input("Nama Lengkap: ")
            ig_un = input("Username IG Baru: ")
            
            create_instagram_account(gm_user, gm_pass, ig_pw, f_name, ig_un)
        
        elif choice == "3":
            PROXIES = update_proxies_from_github()
            
        elif choice == "0":
            print("Selesai.")
            break
        else:
            print("[!] Pilihan tidak valid.")
