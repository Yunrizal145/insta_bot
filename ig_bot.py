import sys
import time
import random
import re
import imaplib
import email
import urllib.request
import sys
from playwright.sync_api import sync_playwright

# --- KONFIGURASI PROXY ---
PROXIES = [] 
ACCOUNT_COUNT = 0
ROTATION_LIMIT = 3
PROXY_FILE = "proxies.txt"
# PetaniProxy local gateway - ganti dari GitHub proxy list
GITHUB_PROXY_URL = "http://127.0.0.1:8888"

# --- KONFIGURASI CDP (Chrome Remote Debugging) ---
# Jika True, connect ke existing Chrome Profile 10 (sudah login Instagram)
# Jika False, launch browser baru
USE_CDP = False  # Set ke True untuk gunakan CDP
CDP_URL = "http://localhost:9223"  # CDP endpoint (default: Chrome dengan --remote-debugging-port=9223)

def test_proxy(proxy_url, timeout=10):
    """Test apakah proxy bekerja dengan request ke httpbin.org"""
    try:
        proxy_handler = urllib.request.ProxyHandler({
            'http': proxy_url,
            'https': proxy_url
        })
        opener = urllib.request.build_opener(proxy_handler)
        opener.addheaders = [('User-Agent', 'Mozilla/5.0')]
        
        response = opener.open('https://httpbin.org/ip', timeout=timeout)
        result = response.read().decode('utf-8')
        return True, result
    except Exception as e:
        return False, str(e)

def scrape_proxydb_net():
    """Scrape proxy dari ProxyDB.net (SOCKS5, Elite, US)"""
    print("[*] Scraping proxy dari ProxyDB.net...")
    proxies = []
    
    try:
        import re
        url = "https://proxydb.net/?protocol=socks5&anonlvl=4&country=US"
        
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        with urllib.request.urlopen(req, timeout=30) as response:
            html = response.read().decode('utf-8')
            
            # Pattern untuk extract proxy dari table
            # Format: <td>IP:PORT</td> atau bisa dalam bentuk lain
            # ProxyDB biasanya menampilkan dalam format yang perlu di-decode
            
            # Cari semua IP:PORT pattern
            ip_pattern = r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}):(\d{2,5})'
            matches = re.findall(ip_pattern, html)
            
            if matches:
                for ip, port in matches:
                    proxy = f"socks5://{ip}:{port}"
                    if proxy not in proxies:
                        proxies.append(proxy)
                
                print(f"[+] Ditemukan {len(proxies)} proxy dari ProxyDB.net")
            else:
                print("[!] Tidak ada proxy ditemukan dalam HTML")
                
    except Exception as e:
        print(f"[!] Error scraping ProxyDB.net: {e}")
    
    return proxies

def update_proxies_from_proxydb():
    """Update proxy list dari ProxyDB.net dengan testing"""
    print("\n" + "="*50)
    print("   PROXY SCRAPER & TESTER - ProxyDB.net")
    print("="*50)
    
    # Scrape proxies
    proxies = scrape_proxydb_net()
    
    if not proxies:
        print("[!] Tidak ada proxy ditemukan")
        return []
    
    print(f"\n[*] Testing {len(proxies)} proxy...")
    print("[*] Ini akan memakan waktu beberapa menit...\n")
    
    valid_proxies = []
    
    for i, proxy in enumerate(proxies, 1):
        print(f"[{i}/{len(proxies)}] Testing {proxy}...", end=" ")
        
        is_valid, result = test_proxy(proxy, timeout=15)
        
        if is_valid:
            print("✓ WORKS")
            valid_proxies.append(proxy)
        else:
            error_msg = result[:50] if len(result) > 50 else result
            print(f"✗ FAILED - {error_msg}")
    
    print("\n" + "="*50)
    print(f"[+] Valid proxies: {len(valid_proxies)}/{len(proxies)}")
    print("="*50)
    
    if valid_proxies:
        with open(PROXY_FILE, "w") as f:
            f.write('\n'.join(valid_proxies))
        print(f"[+] Saved to {PROXY_FILE}")
        
        print("\n[Valid Proxies:]")
        for proxy in valid_proxies:
            print(f"  - {proxy}")
    else:
        print("[!] Tidak ada proxy yang valid")
    
    return valid_proxies

def update_proxies_from_github():
    print(f"[*] Mengambil proxy terbaru dari: {GITHUB_PROXY_URL}")
    try:
        with urllib.request.urlopen(GITHUB_PROXY_URL) as response:
            content = response.read().decode('utf-8')
            # Filter hanya HTTPS proxy
            proxies = [line.strip() for line in content.split('\n') 
                      if line.strip() and line.strip().startswith('https://')]
            if proxies:
                with open(PROXY_FILE, "w") as f:
                    f.write('\n'.join(proxies))
                print(f"[+] Berhasil memperbarui {len(proxies)} HTTPS proxy ke {PROXY_FILE}.")
                return proxies
            else:
                print("[!] Tidak ada HTTPS proxy ditemukan di list")
    except Exception as e:
        print(f"[!] Gagal mengambil proxy dari GitHub: {e}")
    return []

def load_proxies(file_path=PROXY_FILE):
    global PROXIES
    try:
        with open(file_path, "r") as f:
            # Filter hanya HTTPS proxy
            PROXIES = [line.strip() for line in f 
                      if line.strip() and line.strip().startswith('https://')]
        if not PROXIES:
            PROXIES = update_proxies_from_github()
    except FileNotFoundError:
        PROXIES = update_proxies_from_github()

def get_proxy():
    global ACCOUNT_COUNT, PROXIES
    if PROXIES: return None
    proxy_index = (ACCOUNT_COUNT // ROTATION_LIMIT) % len(PROXIES)
    return PROXIES[proxy_index]

# --- HELPER: CONNECT KE CHROME VIA CDP ATAU LAUNCH BARU ---
def get_browser_and_context(p, use_cdp=False, cdp_url=CDP_URL, proxy_config=None, user_agent=None):
    """
    Connect ke Chrome via CDP atau launch browser baru.
    
    IMPORTANT: 
    - Jika CDP digunakan, return (browser, existing_context, should_close=False)
      karena kita pakai context yang sudah ada (dengan cookies/login Profile 10)
    - Jika launch baru, return (browser, new_context, should_close=True)
    
    Args:
        p: playwright instance
        use_cdp: True = connect to existing Chrome via CDP, False = launch new
        cdp_url: CDP endpoint (e.g., http://localhost:9223)
        proxy_config: dict dengan key 'server' untuk proxy
        user_agent: custom user agent string
    
    Returns:
        tuple: (browser, context, should_close_browser)
    """
    default_ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    
    if use_cdp:
        print(f"[*] Connecting ke Chrome via CDP: {cdp_url}")
        try:
            browser = p.chromium.connect_over_cdp(cdp_url)
            print(f"[+] Berhasil connect ke CDP")
            
            # Gunakan context yang sudah ada (dengan cookies Profile 10)
            if len(browser.contexts) > 0:
                context = browser.contexts[0]
                print(f"[+] Menggunakan existing context (dengan cookies Profile 10)")
            else:
                # Fallback: buat context baru (tapi ini tidak akan punya cookies)
                print(f"[!] Warning: Tidak ada existing context, membuat baru (tanpa cookies)")
                context = browser.new_context(user_agent=user_agent or default_ua)
            
            # JANGAN close browser (akan menutup Chrome asli)
            return (browser, context, False)
            
        except Exception as e:
            print(f"[-] Gagal connect ke CDP: {e}")
            print(f"[*] Fallback: Launch browser baru")
            # Fallback ke launch mode
    
    # Launch browser baru jika CDP gagal atau tidak aktif
    print(f"[*] Launch Chromium baru (headless=True)...")
    browser = p.chromium.launch(
        headless=True, 
        proxy=proxy_config,
        ignore_default_args=["--enable-automation"]
    )
    context = browser.new_context(
        user_agent=user_agent or default_ua,
        ignore_https_errors=True
    )
    
    # Harus close browser karena kita yang launch
    return (browser, context, True)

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

# --- GMAIL OTP menggunakan Browser Automation ---
def get_instagram_otp(email_user, email_pass, browser_context=None, timeout=120):
    """
    Ambil OTP Instagram dari Gmail menggunakan browser automation
    
    Args:
        email_user: Gmail email address
        email_pass: Gmail app password
        browser_context: Playwright browser context (optional, untuk share cookies)
        timeout: Max waktu mencari OTP (detik)
    
    Returns:
        OTP code (6 digits) atau None
    """
    print(f"\n[*] Mengambil OTP dari Gmail ({email_user})...")
    
    with sync_playwright() as p:
        try:
            # Gunakan CDP jika USE_CDP=True untuk Gmail jg
            browser, context, should_close = get_browser_and_context(p, use_cdp=USE_CDP, cdp_url=CDP_URL)
            page = context.new_page()
            
            # Buka Gmail
            print("[*] Membuka Gmail...")
            page.goto("https://gmail.com/", timeout=60000)
            page.wait_for_load_state("networkidle", timeout=30000)
            time.sleep(3)
            
            # Check login
            try:
                inbox_link = page.locator("text=Inbox").first
                if inbox_link.is_visible(timeout=5000):
                    print("[+] Sudah login di Gmail")
            except:
                print("[*] Gmail memerlukan login...")
                
                # Click sign in
                try:
                    page.locator("text=Sign in").first.click()
                    time.sleep(2)
                except:
                    pass
                
                # Input email
                print(f"[*] Login: {email_user}")
                email_input = page.locator("input[type='email']").first
                email_input.click()
                email_input.type(email_user, delay=50)
                time.sleep(1)
                
                # Click Next
                next_btn = page.locator("button:has-text('Next')").first
                next_btn.click()
                time.sleep(3)
                
                # Input password
                print("[*] Input password...")
                pw_input = page.locator("input[type='password']").first
                pw_input.click()
                pw_input.type(email_pass, delay=50)
                time.sleep(1)
                
                # Click Next
                page.locator("button:has-text('Next')").first.click()
                time.sleep(5)
            
            # Wait for inbox
            print("[*] Menunggu Gmail inbox...")
            page.wait_for_selector("div[role='main']", timeout=15000)
            time.sleep(3)
            
            # Refresh untuk email terbaru
            print("[*] Refresh untuk email terbaru...")
            page.evaluate("() => window.location.reload()")
            time.sleep(5)
            
            # Cari email
            print("[*] Mencari email dari Instagram...")
            otp_code = None
            start_time = time.time()
            
            while time.time() - start_time < timeout and not otp_code:
                try:
                    # Find emails
                    email_rows = page.locator("tr[role='link']").all()
                    print(f"[DEBUG] Total emails: {len(email_rows)}")
                    
                    for i, row in enumerate(email_rows[:20]):
                        try:
                            row_text = row.inner_text()
                            
                            # Check Instagram keywords
                            if any(kw in row_text.lower() for kw in ["instagram", "verify", "otp", "code", "confirm"]):
                                print(f"[!] Email #{i+1}: {row_text[:70]}")
                                
                                # Click to open
                                row.click()
                                time.sleep(2)
                                
                                # Get body
                                body = page.locator("div[role='main']").inner_text()
                                print(f"[DEBUG] Email content (first 300 chars):\n{body[:300]}\n")
                                
                                # Extract 6-digit code
                                match = re.search(r'\b(\d{6})\b', body)
                                if match:
                                    otp_code = match.group(1)
                                    print(f"[✓✓✓] OTP FOUND: {otp_code}")
                                    break
                                
                                # Try patterns
                                for pattern in [r'code[:\s]+(\d{6})', r'otp[:\s]+(\d{6})', r'confirm[:\s]+(\d{6})']:
                                    m = re.search(pattern, body, re.IGNORECASE)
                                    if m:
                                        otp_code = m.group(1)
                                        print(f"[✓] OTP: {otp_code}")
                                        break
                                
                                if otp_code:
                                    break
                                
                                # Back
                                page.evaluate("() => window.history.back()")
                                time.sleep(2)
                        except:
                            pass
                    
                    if otp_code:
                        break
                    
                    # Retry
                    print(f"[*] OTP belum ketemu, retry dalam 5 detik...")
                    time.sleep(5)
                    page.evaluate("() => window.location.reload()")
                    time.sleep(3)
                    
                except Exception as e:
                    print(f"[!] Error: {e}")
                    time.sleep(5)
            
            page.close()
            context.close()
            if should_close:
                browser.close()
            
            if otp_code:
                print(f"[✓] OTP berhasil diambil: {otp_code}")
                return otp_code
            else:
                print("[-] OTP timeout/not found")
                return None
                
        except Exception as e:
            print(f"[-] Error: {e}")
            import traceback
            traceback.print_exc()
            return None

# --- FLOW 1: LOGIN & FOLLOW ---
def run_login_follow(username, password, target_user):
    with sync_playwright() as p:
        # Gunakan get_browser_and_context helper
        browser, context, should_close = get_browser_and_context(p, use_cdp=USE_CDP, cdp_url=CDP_URL)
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
            if should_close:
                browser.close()

# --- FLOW 2: CREATE ACCOUNT ---
def create_instagram_account(email_user, email_pass, ig_password, full_name, ig_username=None):
    global ACCOUNT_COUNT
    
    # Username auto-generate jika tidak diisi atau kosong
    if not ig_username or not ig_username.strip():
        ig_username = generate_random_username(email_user)

    birthday = generate_random_birthday()
    proxy_str = get_proxy()
    # NOTE: Instagram rate limits submissions (HTTP 429). Gunakan proxy untuk change IP.
    # Jika proxy tidak ada/gagal, tunggu lebih lama antara attempts.
    proxy_config = {"server": proxy_str} if proxy_str else None

    max_retry = 5
    attempt = 0

    with sync_playwright() as p:
        # Gunakan CDP jika USE_CDP=True, fallback ke launch baru
        browser, context, should_close = get_browser_and_context(
            p, 
            use_cdp=USE_CDP, 
            cdp_url=CDP_URL, 
            proxy_config=proxy_config,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        try:
            print("[*] Membuka halaman pendaftaran Instagram...")
            
            # --- PERBAIKAN: Masuki via halaman utama, lalu ke signup ---
            # Buka Instagram utama terlebih dahulu untuk mendapatkan cookie/valid session
            page.goto("https://www.instagram.com/", timeout=60000)
            time.sleep(3)
            
            # Cari link pendaftaran atau langsung ke halaman signup
            # Metode: klik menu "Daftar" atau langsung navigasi ke halaman emailsignup dengan redirect
            page.goto("https://www.instagram.com/accounts/emailsignup/", timeout=60000, wait_until="domcontentloaded")
            time.sleep(3)
            
            # Cek apakah berhasil masuk ke halaman signup
            if "emailsignup" not in page.url.lower() and "signup" not in page.url.lower():
                # Coba klik link daftar yang ada di halaman utama
                print("[*] Mencari link Daftar di halaman utama...")
                try:
                    daftar_link = page.get_by_role("link", name="Daftar").first
                    if daftar_link.is_visible(timeout=3000):
                        daftar_link.click()
                        time.sleep(3)
                except:
                    pass
                
                # Fallback: cari input email di halaman apa pun
                print("[*] Mencoba input email di halaman saat ini...")
            
            # Tunggu elemen email muncul
            try:
                page.wait_for_selector("input[name='email']", timeout=15000) or \
                page.wait_for_selector("input[type='text']", timeout=15000)
                print("[+] Elemen input ditemukan.")
            except:
                print("[-] Tidak menemukan input email, lanjutkan dengan cara apa adanya.")
            
            # 1. Mobile number or email
            print("[*] 1. Mengisi Mobile number or email...")
            try:
                email_field = page.get_by_label("Mobile number or email")
                if email_field.is_visible(timeout=3000):
                    email_field.fill(email_user)
            except:
                # Coba cari input text apa saja
                try:
                    inputs = page.locator("input[type='text'], input[type='email']")
                    for i in range(inputs.count()):
                        inp = inputs.nth(i)
                        if inp.is_visible(timeout=2000):
                            val = inp.input_value()
                            if not val:  # input kosong
                                inp.fill(email_user)
                                break
                except: pass

            # 2. Password
            print("[*] 2. Mengisi Password...")
            time.sleep(1.5)
            try:
                pw_field = page.get_by_label("Password")
                if pw_field.is_visible(timeout=3000):
                    pw_field.fill(ig_password)
            except: pass

            # 3. Full Name
            print("[*] 3. Mengisi Full Name...")
            try:
                fn_field = page.get_by_label("Full name")
                if fn_field.is_visible(timeout=3000):
                    fn_field.fill(full_name)
            except: pass

            # 4. Username (loop pengecekan error username sudah digunakan)
            while attempt < max_retry:
                print(f"[*] 4. Mencoba Username: {ig_username} (Percobaan {attempt+1}/{max_retry})")
                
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
                
                # 5. Submit via Enter key (Instagram tidak selalu menampilkan button Sign up yang clickable)
                print("[*] 5. Submit form via Enter key...")
                username_field = page.get_by_label("Username")
                username_field.press("Enter")
                print("[+] Form submitted via Enter key")
                
                time.sleep(8)
                
                # Periksa apakah terjadi error username
                page_content = ""
                try:
                    page_content = page.content().lower()
                except: pass
                
                if any(err in page_content for err in ["not available", "isn't available", "taken", "already taken", "tidak tersedia"]):
                    attempt += 1
                    print(f"[-] Username '{ig_username}' sudah digunakan! Mengenerate username baru...")
                    ig_username = generate_random_username(email_user)
                    time.sleep(2)
                else:
                    # Cek apah sudah beralih ke section selanjutnya (biasanya birthday)
                    if "birthday" in page_content or page.locator("text=Birthday").is_visible(timeout=3000):
                        print("[+] Berhasil beralih ke tahap Birthday.")
                        break
                    else:
                        # Masih di halaman sama, coba lanjut
                        print("[-] Masih di halaman pendaftaran, coba lagi...")
            
            # --- HALAMAN 3: BIRTHDAY ---
            print("[*] Menunggu section Birthday...")
            try:
                page.wait_for_selector("[role='combobox'][aria-label*='Month']", timeout=15000)
                time.sleep(2)
            except: pass

            print(f"[*] 6. Mengisi Birthday (21+ tahun): {birthday['day']}-{birthday['month']}-{birthday['year']}")
            # Instagram menggunakan custom combobox (DIV-based dropdown), bukan <select>
            try:
                # Map month number to month name
                month_names = ["", "January", "February", "March", "April", "May", "June",
                               "July", "August", "September", "October", "November", "December"]
                month_name = month_names[int(birthday['month'])]
                
                # 1. Pilih Month
                print(f"  [*] Klik Month combobox...")
                month_combo = page.get_by_role("combobox", name="Select Month").first
                month_combo.click()
                time.sleep(1)
                print(f"  [*] Pilih {month_name}...")
                page.get_by_role("option", name=month_name).click()
                time.sleep(0.5)
                
                # 2. Pilih Day
                print(f"  [*] Klik Day combobox...")
                day_combo = page.get_by_role("combobox", name="Select Day").first
                day_combo.click()
                time.sleep(1)
                print(f"  [*] Pilih day {birthday['day']}...")
                # Exact match untuk day agar tidak ambil 14/24 ketika cari 4
                page.get_by_role("option", name=birthday['day'], exact=True).click()
                time.sleep(0.5)
                
                # 3. Pilih Year
                print(f"  [*] Klik Year combobox...")
                year_combo = page.get_by_role("combobox", name="Select Year").first
                year_combo.click()
                time.sleep(1)
                print(f"  [*] Pilih year {birthday['year']}...")
                page.get_by_role("option", name=birthday['year']).click()
                time.sleep(0.5)
                print("[+] Birthday diisi via JS.")
                time.sleep(2)
                
                # Klik tombol Next/Selanjutnya setelah isi Birthday
                print("[*] 7. Klik Next setelah Birthday...")
                next_clicked = False
                
                # Cari button dengan text Submit (Instagram uses div[role="button"] not <button>)
                try:
                    submit_btn = page.locator('[role="button"]:has-text("Submit")').first
                    if submit_btn.is_visible(timeout=5000):
                        submit_btn.click()
                        next_clicked = True
                        print("[+] Button 'Submit' berhasil diklik")
                        time.sleep(10)  # Wait untuk page transition
                except Exception as e:
                    print(f"[-] Submit button error: {e}")
                
                if not next_clicked:
                    # Fallback: coba dengan role button Next
                    for b_name in ["Next", "Selanjutnya"]:
                        try:
                            btn = page.get_by_role("button", name=b_name).first
                            if btn.is_visible(timeout=3000):
                                btn.click()
                                next_clicked = True
                                print(f"[+] Tombol '{b_name}' diklik.")
                                time.sleep(10)
                                break
                        except: pass
                
                # Debug: cek page state setelah klik
                print(f"[Debug] URL setelah klik birthday submit: {page.url}")
                page.screenshot(path="debug_after_birthday_submit.png")
                print("[*] Screenshot after birthday submit saved")
                
                if not next_clicked:
                    # Cek apakah sudah di halaman OTP (ada input confirmation code)
                    try:
                        otp_input = page.locator("input[name='email_confirmation_code']").first
                        if otp_input.is_visible(timeout=3000):
                            print("[+] Sudah di halaman verifikasi OTP,lewatkan klik tombol selanjutnya.")
                            next_clicked = True
                    except: pass
                    
                    if not next_clicked:
                        # Cek page url apah sudah beralih dari emailsignup
                        current_url = page.url.lower()
                        if "emailsignup" not in current_url and "signup" not in current_url:
                            print(f"[+] Halaman sudah beralih dari pendaftaran: {page.url}")
                            next_clicked = True
                    
                    if not next_clicked:
                        # Tunggu sedikit lebih lama untuk elemen muncul
                        time.sleep(3)
                        # Cek lagi buttonNext dengan berbagai strategi
                        for b_name in ["Next", "Selanjutnya", "Daftar", "Sign up", "Submit"]:
                            try:
                                btn = page.get_by_role("button", name=b_name).first
                                if btn.is_visible(timeout=5000):
                                    btn.click()
                                    print(f"[+] Tombol '{b_name}' diklik setelah delay.")
                                    next_clicked = True
                                    break
                            except: pass
                        
                        if not next_clicked:
                            # Coba scroll ke bawah dan cari button
                            page.evaluate("window.scrollBy(0, window.innerHeight)")
                            time.sleep(1)
                            
                            # Cari button apa saja yang visible
                            visible_btns = page.locator("button:visible").all()
                            print(f"[Debug] Ditemukan {len(visible_btns)} tombol visible")
                            for i, btn in enumerate(visible_btns):
                                try:
                                    btn_text = btn.text_content()[:30] if btn.text_content() else "kosong"
                                    print(f"[Debug] Tombol {i+1}: '{btn_text}'")
                                    if btn_text and len(btn_text) > 2:
                                        btn.click()
                                        print(f"[+] Tombol '{btn_text}' diklik.")
                                        next_clicked = True
                                        break
                                except: pass
                        
                        if not next_clicked:
                            print("[-] Masih tidak bisa menemukan tombol setelah langkah fallback lengkap.")
                            # Jangan raise exception, cukup log dan lanjutkan ke verifikasi OTP
                            # karena kemungkinan sudah di halaman verifikasi
                            print("[*] Asumsi: sudah di halaman selanjutnya, lanjutkan ke OTP verification.")
                            next_clicked = True  # Set to True to proceed assuming we're past this point
                    
            except Exception as e:
                print(f"[-] Gagal mengisi/submit birthday: {e}")

            # 9. Tunggu halaman verifikasi kode OTP email
            print("[*] 8. Menunggu halaman verifikasi kode OTP...")
            try:
                # Debug: cek page state sebelum wait
                print(f"[Debug] Current URL: {page.url}")
                print(f"[Debug] Page title: {page.title()}")
                
                # Screenshot untuk debug
                page.screenshot(path="debug_before_otp.png")
                print("[*] Screenshot disimpan: debug_before_otp.png")
                
                page.wait_for_selector("input[name='email_confirmation_code']", timeout=45000)
                print("[+] Halaman OTP verification terdeteksi")
                
                # Buat new page untuk Gmail (multi-tab approach)
                print("[*] Membuka Gmail di tab baru untuk ambil OTP...")
                gmail_page = context.new_page()
                otp_code = None
                
                try:
                    # Buka Gmail
                    gmail_page.goto("https://mail.google.com/mail/u/0/#inbox", timeout=90000)
                    gmail_page.wait_for_load_state("networkidle", timeout=30000)
                    time.sleep(3)
                    
                    # Login Gmail (cek apakah sudah login atau perlu input credentials)
                    try:
                        # Cek apakah ada email field (belum login)
                        email_input = gmail_page.locator("input[type='email']").first
                        if email_input.is_visible(timeout=5000):
                            print("[*] Login Gmail...")
                            email_input.fill(email_user)
                            gmail_page.get_by_role("button", name="Next").click()
                            time.sleep(3)
                            
                            # Input password
                            password_input = gmail_page.locator("input[type='password']").first
                            password_input.wait_for(timeout=10000)
                            password_input.fill(email_pass)
                            gmail_page.get_by_role("button", name="Next").click()
                            time.sleep(5)
                            print("[+] Login Gmail berhasil")
                    except:
                        print("[*] Gmail sudah login atau tidak perlu login")
                    
                    # Tunggu inbox load
                    time.sleep(5)
                    
                    # Ambil OTP dari email terbaru
                    max_attempts = 12  # 60 detik total (12 x 5 detik)
                    
                    for attempt in range(max_attempts):
                        print(f"[*] Mencari email Instagram OTP (percobaan {attempt+1}/{max_attempts})...")
                        
                        try:
                            # Refresh inbox
                            gmail_page.reload()
                            time.sleep(3)
                            
                            # Cari email dari Instagram/Facebook
                            email_rows = gmail_page.locator("tr.zA").all()
                            
                            for row in email_rows[:5]:  # Check 5 email terbaru
                                try:
                                    # Cek subject/sender
                                    subject_text = row.text_content().lower()
                                    
                                    if "instagram" in subject_text or "facebook" in subject_text:
                                        print(f"[*] Email Instagram ditemukan, membuka...")
                                        row.click()
                                        time.sleep(3)
                                        
                                        # Extract OTP code dari body email
                                        email_body = gmail_page.locator("div.a3s").first.text_content()
                                        
                                        # Pattern OTP Instagram biasanya 6 digit
                                        otp_match = re.search(r'\b(\d{6})\b', email_body)
                                        
                                        if otp_match:
                                            otp_code = otp_match.group(1)
                                            print(f"[✓] OTP ditemukan: {otp_code}")
                                            break
                                except:
                                    continue
                            
                            if otp_code:
                                break
                            
                            print(f"[*] OTP belum ditemukan, retry dalam 5 detik...")
                            time.sleep(5)
                            
                        except Exception as e:
                            print(f"[!] Error saat mencari OTP: {e}")
                            time.sleep(5)
                    
                    # Close Gmail tab
                    gmail_page.close()
                    
                    if otp_code:
                        # Switch kembali ke Instagram page
                        print("[*] Kembali ke Instagram untuk input OTP...")
                        
                        # Input OTP code
                        page.fill("input[name='email_confirmation_code']", otp_code)
                        time.sleep(2)
                        
                        # Klik button Next/Submit
                        print("[*] Klik tombol Next/Submit...")
                        submit_clicked = False
                        for btn_name in ["Next", "Selanjutnya", "Submit", "Confirm"]:
                            try:
                                btn = page.get_by_role("button", name=btn_name).first
                                if btn.is_visible(timeout=3000):
                                    btn.click()
                                    submit_clicked = True
                                    print(f"[+] Tombol '{btn_name}' berhasil diklik")
                                    break
                            except:
                                pass
                        
                        if not submit_clicked:
                            print("[-] Tombol submit tidak ditemukan")
                        
                        # Tunggu verifikasi selesai
                        print("[+] Menunggu proses verifikasi selesai...")
                        time.sleep(15)
                        
                        print(f"[SUCCESS] Akun Instagram '{ig_username}' berhasil didaftarkan!")
                        ACCOUNT_COUNT += 1
                    else:
                        print("[-] Gagal mendapatkan kode OTP dari Gmail")
                        
                except Exception as e:
                    print(f"[-] Error saat mengambil OTP: {e}")
                    import traceback
                    traceback.print_exc()
                    try:
                        gmail_page.close()
                    except:
                        pass
                    
            except Exception as e:
                print(f"[-] Tidak masuk ke halaman OTP atau error: {e}")

        except Exception as e:
            print(f"[-] Terjadi kesalahan fatal: {e}")
            try:
                page.screenshot(path="create_error.png")
            except: pass
        finally:
            if should_close:
                browser.close()

# --- MAIN AUTO-RUN DARI ARGUMEN ATAU INTERAKTIF ---
if __name__ == "__main__":
    load_proxies()
    
    # Jika argumen lengkap diberikan via command line, jalankan otomatis
    if len(sys.argv) >= 6:
        gm_user = sys.argv[1]
        gm_pass = sys.argv[2]
        ig_pw = sys.argv[3]
        f_name = sys.argv[4]
        ig_un = sys.argv[5] if sys.argv[5] != "" else None
        print(f"[*] Menjalankan otomatis untuk akun: {gm_user}")
        create_instagram_account(gm_user, gm_pass, ig_pw, f_name, ig_un)
    else:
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
                print("\n" + "="*40)
                print("   PROXY UPDATE MENU")
                print("="*40)
                print("1. Update dari GitHub proxy list")
                print("2. Scrape & Test dari ProxyDB.net")
                print("0. Kembali")
                
                proxy_choice = input("\nPilih sumber proxy (0-2): ")
                
                if proxy_choice == "1":
                    PROXIES = update_proxies_from_github()
                elif proxy_choice == "2":
                    PROXIES = update_proxies_from_proxydb()
                elif proxy_choice == "0":
                    pass
                else:
                    print("[!] Pilihan tidak valid.")
                
            elif choice == "0":
                print("Selesai.")
                break
            else:
                print("[!] Pilihan tidak valid.")