import time
import random
import re
import imaplib
import email
import urllib.request
from playwright.sync_api import sync_playwright

# --- KONFIGURASI PROXY ---
PROXIES = [] 
ACCOUNT_COUNT = 0
ROTATION_LIMIT = 3
PROXY_FILE = "proxies.txt"
GITHUB_PROXY_URL = "https://raw.githubusercontent.com/iplocate/free-proxy-list/main/all-proxies.txt"

def update_proxies_from_github():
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
    except Exception as e:
        print(f"[!] Gagal mengambil proxy dari GitHub: {e}")
    return []

def load_proxies(file_path=PROXY_FILE):
    global PROXIES
    try:
        with open(file_path, "r") as f:
            PROXIES = [line.strip() for line in f if line.strip()]
        if not PROXIES:
            PROXIES = update_proxies_from_github()
    except FileNotFoundError:
        PROXIES = update_proxies_from_github()

def get_proxy():
    global ACCOUNT_COUNT, PROXIES
    if not PROXIES: return None
    proxy_index = (ACCOUNT_COUNT // ROTATION_LIMIT) % len(PROXIES)
    return PROXIES[proxy_index]

# --- UTILS UNTUK DATA ACAK ---
def generate_random_username(email_user):
    name_part = email_user.split('@')[0]
    clean_name = re.sub(r'[^a-zA-Z0-9]', '', name_part)
    suffixes = [str(random.randint(100, 9999)), str(random.randint(1980, 2010)), "_off", ".official", "_id", ".real"]
    return f"{clean_name[:10]}{random.choice(suffixes)}"

def generate_random_birthday():
    year = random.randint(1985, 2002)
    month = str(random.randint(1, 12))
    day = str(random.randint(1, 28))
    return {"day": day, "month": month, "year": str(year)}

# --- GMAIL IMAP OTP ---
def get_instagram_otp(email_user, email_pass):
    print("[*] Menghubungkan ke Gmail untuk mengambil OTP...")
    try:
        time.sleep(20)
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(email_user, email_pass)
        mail.select("inbox")
        status, messages = mail.search(None, '(FROM "no-reply@mail.instagram.com")')
        if status == 'OK':
            mail_ids = messages[0].split()
            if mail_ids:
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
                        otp = re.search(r"(\d{6})", body)
                        if otp: return otp.group(1)
        mail.logout()
    except Exception as e:
        print(f"[-] Error mengambil OTP: {e}")
    return None

# --- FLOW 1: LOGIN & FOLLOW ---
def run_login_follow(username, password, target_user):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        try:
            print("[*] Membuka Instagram...")
            page.goto("https://www.instagram.com/accounts/login/", timeout=60000)
            page.get_by_label("Phone number, username, or email").fill(username)
            page.get_by_label("Password").fill(password)
            page.get_by_role("button", name="Log in").click()
            time.sleep(5)
            for _ in range(2):
                try:
                    not_now = page.locator("text=Not Now").first
                    if not_now.is_visible(timeout=3000):
                        not_now.click()
                except: pass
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
def create_instagram_account(email_user, email_pass, ig_password, full_name, ig_username=None):
    global ACCOUNT_COUNT
    
    if not ig_username or not ig_username.strip():
        ig_username = generate_random_username(email_user)

    birthday = generate_random_birthday()
    proxy_str = get_proxy()
    proxy_config = {"server": proxy_str} if proxy_str else None

    max_retry = 5
    attempt = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, proxy=proxy_config, ignore_default_args=["--enable-automation"])
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            ignore_https_errors=True
        )
        page = context.new_page()
        
        try:
            print("[*] Membuka halaman pendaftaran Instagram...")
            page.goto("https://www.instagram.com/accounts/emailsignup/", timeout=60000)
            time.sleep(4)

            # 1. Mobile number or email
            print("[*] 1. Mengisi Mobile number or email...")
            page.get_by_label("Mobile number or email").fill(email_user)

            # 2. Password
            print("[*] 2. Mengisi Password...")
            page.get_by_label("Password").fill(ig_password)
            time.sleep(2)

            # 3. Birthday (Month, Day, Year) - Menggunakan filter ketat untuk menghindari selector bahasa
            print(f"[*] 3. Mengisi Birthday (21+ tahun): {birthday['day']}-{birthday['month']}-{birthday['year']}")
            birthday_filled = False
            
            try:
                # Cari elemen select yang BUKAN language switcher (tidak ada aria-label bahasa)
                # Di form registrasi IG, select birthday biasanya memiliki title/name atau urutan spesifik di dalam form container
                time.sleep(2)
                
                # Coba cari select dengan title atau title-like atau query semua select kecuali language
                all_selects = page.locator("select")
                form_selects = []
                for i in range(all_selects.count()):
                    sel = all_selects.nth(i)
                    aria = sel.get_attribute("aria-label") or ""
                    if "language" not in aria.lower() and "bahasa" not in aria.lower():
                        form_selects.append(sel)
                
                if len(form_selects) >= 3:
                    form_selects[0].select_option(birthday['month'])
                    print("[+] Birthday Month terpilih.")
                    time.sleep(0.5)
                    
                    form_selects[1].select_option(birthday['day'])
                    print("[+] Birthday Day terpilih.")
                    time.sleep(0.5)
                    
                    form_selects[2].select_option(birthday['year'])
                    print("[+] Birthday Year terpilih.")
                    birthday_filled = True
                else:
                    # Fallback jika kurang dari 3, coba ambil elemen select berurutan di dalam main container
                    print("[-] Mencoba fallback selector birthday...")
                    page.locator("span select, div select").first.select_option(birthday['month'])
                    time.sleep(0.5)
                    page.locator("span select, div select").nth(1).select_option(birthday['day'])
                    time.sleep(0.5)
                    page.locator("span select, div select").nth(2).select_option(birthday['year'])
                    birthday_filled = True
                    print("[+] Birthday diisi via container select fallback.")
            except Exception as e:
                print(f"[-] Gagal mengisi birthday otomatis: {e}")

            # 4. Full Name
            print("[*] 4. Mengisi Full Name...")
            time.sleep(1.5)
            full_name_filled = False
            
            try:
                fn_field = page.get_by_label("Full name")
                if fn_field.is_visible(timeout=3000):
                    fn_field.fill(full_name)
                    full_name_filled = True
                    print("[+] Full Name terisi via get_by_label.")
            except: pass

            if not full_name_filled:
                try:
                    fn_field = page.locator("input[aria-label*='Full name']").first
                    if fn_field.is_visible(timeout=3000):
                        fn_field.fill(full_name)
                        full_name_filled = True
                        print("[+] Full Name terisi via aria-label.")
                except: pass

            if not full_name_filled:
                try:
                    text_inputs = page.locator("input[type='text']")
                    for i in range(text_inputs.count()):
                        inp = text_inputs.nth(i)
                        val = inp.input_value()
                        if val and val != email_user and val != ig_password:
                            inp.fill(full_name)
                            full_name_filled = True
                            print(f"[+] Full Name terisi via input text ke-{i+1}.")
                            break
                except: pass

            # 5. Username (dengan loop pengecekan error username sudah digunakan)
            while attempt < max_retry:
                print(f"[*] 5. Mencoba Username: {ig_username} (Percobaan {attempt+1}/{max_retry})")
                
                try:
                    username_field = page.get_by_label("Username")
                    username_field.click()
                    username_field.press("Control+A")
                    username_field.press("Backspace")
                    username_field.fill(ig_username)
                except:
                    un_inputs = page.locator("input[aria-label*='Username']")
                    if un_inputs.count() > 0:
                        un_inputs.first.fill(ig_username)

                time.sleep(1.5)
                
                # 6. Klik tombol Submit (Sign up / Daftar)
                print("[*] 6. Klik tombol Submit (Sign up / Daftar)...")
                clicked_success = False
                
                # Coba berbagai kemungkinan nama tombol dari Meta (Sign up / Daftar)
                btn_names = ["Sign up", "Daftar", "Next", "Selanjutnya"]
                for b_name in btn_names:
                    try:
                        btn = page.get_by_role("button", name=b_name).first
                        if btn.is_visible(timeout=2000):
                            btn.click()
                            clicked_success = True
                            print(f"[+] Tombol '{b_name}' berhasil diklik.")
                            break
                    except: pass
                
                if not clicked_success:
                    # Fallback klik tombol bertipe submit atau button terakhir di form
                    try:
                        page.locator("button[type='submit']").click()
                        clicked_success = True
                        print("[+] Tombol submit diklik via type='submit'.")
                    except:
                        # Klik button apa saja di dalam form
                        page.locator("form button").last.click()
                        clicked_success = True
                        print("[+] Tombol submit diklik via form button last.")

                time.sleep(5)
                
                # Cek apakah ada error "username not available / taken"
                error_detected = False
                try:
                    page_content = page.content()
                    if any(err in page_content.lower() for err in ["not available", "isn't available", "taken", "already taken", "tidak tersedia"]):
                        error_detected = True
                except:
                    pass
                
                if error_detected:
                    attempt += 1
                    print(f"[-] Username '{ig_username}' sudah digunakan! Mengenerate username baru...")
                    ig_username = generate_random_username(email_user)
                    time.sleep(2)
                else:
                    print(f"[+] Username '{ig_username}' tersedia dan berhasil disubmit!")
                    break
            
            if attempt >= max_retry:
                print("[-] Gagal mendapatkan username unik setelah beberapa kali percobaan.")
                return

            # 7. Tunggu halaman verifikasi kode OTP email
            print("[*] Menunggu halaman verifikasi kode OTP...")
            page.wait_for_selector("input[name='email_confirmation_code']", timeout=35000)
            
            # Ambil OTP dari Gmail
            otp_code = get_instagram_otp(email_user, email_pass)
            
            if otp_code:
                print(f"[+] Memasukkan kode OTP: {otp_code}")
                page.fill("input[name='email_confirmation_code']", otp_code)
                page.get_by_role("button", name="Next").click()
                print("[+] Menunggu proses verifikasi selesai...")
                time.sleep(15)
                
                print(f"[SUCCESS] Akun Instagram '{ig_username}' berhasil didaftarkan!")
                ACCOUNT_COUNT += 1
            else:
                print("[-] Gagal mendapatkan kode OTP dari Gmail.")

        except Exception as e:
            print(f"[-] Terjadi kesalahan saat pendaftaran: {e}")
            page.screenshot(path="create_error.png")
            print("[*] Screenshot kegagalan disimpan sebagai create_error.png")
        finally:
            browser.close()

# --- MAIN MENU ---
if __name__ == "__main__":
    load_proxies()
    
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
            ig_un = input("Username IG Baru (Tekan Enter untuk generate acak): ")
            
            create_instagram_account(gm_user, gm_pass, ig_pw, f_name, ig_un)
        
        elif choice == "3":
            PROXIES = update_proxies_from_github()
            
        elif choice == "0":
            print("Selesai.")
            break
        else:
            print("[!] Pilihan tidak valid.")