from playwright.sync_api import sync_playwright
import time

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)  # GUI visible
    context = browser.new_context(
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
    )
    page = context.new_page()
    page.set_default_timeout(60000)
    
    try:
        # Signup form
        page.goto('https://www.instagram.com/accounts/emailsignup/', timeout=90000)
        time.sleep(5)
        
        print("1. Fill form...")
        page.get_by_label("Mobile number or email").fill('alexandra14301@gmail.com')
        time.sleep(1)
        page.get_by_label("Password").fill('TestIG123!')
        time.sleep(1)
        page.get_by_label("Full name").fill('Alexandra Test')
        time.sleep(1)
        page.get_by_label("Username").fill('alexandra1_test222')
        time.sleep(2)
        
        print("2. Submit dengan Enter...")
        page.get_by_label("Username").press("Enter")
        time.sleep(10)
        
        print(f"3. URL sekarang: {page.url}")
        
        if page.locator("text=Birthday").is_visible(timeout=5000):
            print("4. Birthday page ditemukan!")
            
            # Fill birthday
            print("5. Fill birthday...")
            page.get_by_role("combobox", name="Select Month").first.click()
            time.sleep(1)
            page.get_by_role("option", name="January").click()
            time.sleep(1)
            
            page.get_by_role("combobox", name="Select Day").first.click()
            time.sleep(1)
            page.get_by_role("option", name="15", exact=True).click()
            time.sleep(1)
            
            page.get_by_role("combobox", name="Select Year").first.click()
            time.sleep(1)
            page.get_by_role("option", name="1990").click()
            time.sleep(2)
            
            print("6. Birthday filled. LIHAT BROWSER - klik Submit button secara manual atau tunggu script klik...")
            time.sleep(5)
            
            print("7. Clicking Submit button...")
            submit_btn = page.locator('[role="button"]:has-text("Submit")').first
            
            if submit_btn.is_visible(timeout=3000):
                print("   Submit button visible, clicking...")
                submit_btn.click()
                print("   Submit clicked!")
            else:
                print("   Submit button NOT visible")
            
            time.sleep(10)
            
            print(f"8. URL setelah submit: {page.url}")
            
            if "emailsignup" not in page.url.lower():
                print("   ✓ URL berubah! Mungkin sudah ke halaman berikutnya")
            else:
                print("   ✗ URL masih sama, submit tidak bekerja")
        
        # Tunggu sebelum close
        print("\n[Jangan tutup browser, amati apa yang terjadi]")
        time.sleep(30)
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    
    browser.close()
