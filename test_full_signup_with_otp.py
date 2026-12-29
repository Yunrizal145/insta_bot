#!/usr/bin/env python3
"""
Complete flow: Instagram signup + Gmail OTP verification
1. Fill Instagram form
2. Submit
3. Open Gmail tab
4. Login if needed
5. Get OTP from email
6. Back to Instagram
7. Input OTP
8. Verify success
"""
import time
import re
from playwright.sync_api import sync_playwright

def extract_otp_from_text(text):
    """Extract OTP code dari email body"""
    # Instagram OTP usually 6 digits
    patterns = [
        r'\b(\d{6})\b',  # 6 digits
        r'code[:\s]+(\d{6})',  # "code: 123456"
        r'otp[:\s]+(\d{6})',  # "otp: 123456"
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    
    return None

def test_full_signup_with_otp():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=['--disable-blink-features=AutomationControlled']
        )
        
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        
        # Instagram credentials
        email = "testfullflow999@gmail.com"
        full_name = "Test Full Flow User"
        username = "testfullflow999xyz"
        ig_password = "TestPass123!"
        
        # Gmail credentials (dari email)
        gmail_email = email  # Same as Instagram email
        gmail_password = "ngse mqfv scqs gqht"  # App password dari Gmail
        
        try:
            print("[*] FULL SIGNUP FLOW WITH OTP")
            print("=" * 60)
            
            # --- TAB 1: INSTAGRAM ---
            print("\n[TAB 1] INSTAGRAM SIGNUP")
            print("-" * 40)
            
            page_ig = context.new_page()
            
            print("[1] Membuka Instagram signup...")
            page_ig.goto("https://www.instagram.com/accounts/emailsignup/", timeout=60000)
            page_ig.wait_for_load_state("networkidle", timeout=30000)
            time.sleep(2)
            
            print("[2] Mengisi form Instagram...")
            page_ig.get_by_label("Mobile number or email").fill(email)
            time.sleep(0.3)
            page_ig.get_by_label("Full name").fill(full_name)
            time.sleep(0.3)
            page_ig.get_by_label("Username").fill(username)
            time.sleep(0.3)
            page_ig.get_by_label("Password").fill(ig_password)
            time.sleep(2)
            
            # Wait for birthday
            print("[3] Menunggu Birthday section...")
            page_ig.wait_for_selector("[role='combobox'][aria-label*='Month']", timeout=15000)
            time.sleep(2)
            
            # Fill birthday
            print("[4] Mengisi Birthday (May 20, 1986)...")
            month_combo = page_ig.get_by_role("combobox", name="Select Month").first
            month_combo.click()
            time.sleep(0.5)
            page_ig.get_by_role("option", name="May").click()
            time.sleep(0.3)
            
            day_combo = page_ig.get_by_role("combobox", name="Select Day").first
            day_combo.click()
            time.sleep(0.5)
            page_ig.get_by_role("option", name="20").click()
            time.sleep(0.3)
            
            year_combo = page_ig.get_by_role("combobox", name="Select Year").first
            year_combo.click()
            time.sleep(0.5)
            page_ig.get_by_role("option", name="1986").click()
            time.sleep(2)
            
            print("[5] Klik Submit...")
            submit_btn = page_ig.get_by_role("button", name="Submit").first
            submit_btn.click()
            
            print("[!] Waiting untuk Instagram response...")
            time.sleep(10)
            
            # Check Instagram response
            ig_url = page_ig.url
            print(f"[DEBUG] Instagram URL after submit: {ig_url}")
            
            if "otp" in ig_url.lower() or "verify" in ig_url.lower():
                print("[✓] Instagram minta verifikasi OTP!")
            else:
                print("[!] Instagram masih di emailsignup (possible 429 rate limit)")
            
            page_ig.screenshot(path="ig_after_submit.png")
            
            # --- TAB 2: GMAIL ---
            print("\n[TAB 2] GMAIL - GET OTP")
            print("-" * 40)
            
            page_gmail = context.new_page()
            
            print("[1] Membuka Gmail...")
            page_gmail.goto("https://gmail.com/", timeout=60000)
            page_gmail.wait_for_load_state("networkidle", timeout=30000)
            time.sleep(2)
            
            # Check if login needed
            try:
                login_button = page_gmail.locator("text=Sign in").first
                if login_button.is_visible(timeout=2000):
                    print("[2] Gmail membutuhkan login...")
                    page_gmail.click("text=Sign in")
                    time.sleep(2)
            except:
                pass
            
            # Try email input
            try:
                email_input = page_gmail.locator("input[type='email']").first
                if email_input.is_visible(timeout=2000):
                    print("[3] Input email Gmail...")
                    email_input.fill(gmail_email)
                    time.sleep(1)
                    
                    # Click Next
                    page_gmail.locator("button:has-text('Next')").first.click()
                    time.sleep(3)
            except Exception as e:
                print(f"[!] Email input error: {e}")
            
            # Try password input
            try:
                password_input = page_gmail.locator("input[type='password']").first
                if password_input.is_visible(timeout=2000):
                    print("[4] Input password Gmail...")
                    password_input.fill(gmail_password)
                    time.sleep(1)
                    
                    # Click Next
                    page_gmail.locator("button:has-text('Next')").first.click()
                    time.sleep(5)
            except Exception as e:
                print(f"[!] Password input error: {e}")
            
            # Wait for Gmail to load
            print("[5] Menunggu Gmail inbox...")
            try:
                page_gmail.wait_for_selector("span:has-text('Inbox')", timeout=10000)
                time.sleep(3)
            except:
                pass
            
            # Look for Instagram email
            print("[6] Mencari email dari Instagram...")
            page_gmail.screenshot(path="gmail_inbox_before.png")
            
            # Refresh if needed
            page_gmail.reload()
            time.sleep(5)
            
            # Look for OTP email
            otp_code = None
            try:
                # Find email dengan subject Instagram, Verification, atau OTP
                email_rows = page_gmail.locator("div[role='main'] tr").all()
                print(f"[DEBUG] Total emails: {len(email_rows)}")
                
                for i, row in enumerate(email_rows[:10]):  # Check first 10 emails
                    try:
                        subject_text = row.inner_text()
                        print(f"  Email {i+1}: {subject_text[:100]}")
                        
                        # Check if Instagram-related
                        if any(keyword in subject_text.lower() for keyword in ["instagram", "verify", "otp", "code", "confirm"]):
                            print(f"    [!] Potential OTP email found!")
                            
                            # Click to open
                            row.click()
                            time.sleep(2)
                            
                            # Get email content
                            email_content = page_gmail.locator("body").inner_text()
                            print(f"\n[EMAIL CONTENT]:\n{email_content[:500]}\n")
                            
                            # Extract OTP
                            otp_code = extract_otp_from_text(email_content)
                            
                            if otp_code:
                                print(f"[✓✓✓] OTP CODE FOUND: {otp_code}")
                                break
                            else:
                                print("[!] Email found tetapi OTP tidak terdeteksi")
                                
                                # Try manual search
                                print("[DEBUG] Searching untuk 6-digit code di email...")
                                numbers = re.findall(r'\d+', email_content)
                                for num in numbers:
                                    if len(num) == 6:
                                        otp_code = num
                                        print(f"[✓] Found potential OTP: {otp_code}")
                                        break
                            
                            break
                    except:
                        pass
                
                if not otp_code:
                    print("[-] OTP tidak ditemukan di Gmail inbox")
                    print("[!] Mungkin email belum sampai atau format berbeda")
                
            except Exception as e:
                print(f"[-] Error saat membaca Gmail: {e}")
            
            page_gmail.screenshot(path="gmail_otp_search.png")
            
            # --- TAB 3: INSTAGRAM OTP INPUT ---
            if otp_code:
                print("\n[TAB 3] INSTAGRAM - INPUT OTP")
                print("-" * 40)
                
                print(f"[1] Kembali ke Instagram tab...")
                print(f"[2] Input OTP: {otp_code}")
                
                # Look for OTP input field
                try:
                    # Mungkin ada input dengan placeholder "code" atau "otp"
                    otp_inputs = page_ig.locator("input[type='text'], input[type='number']").all()
                    
                    for inp in otp_inputs:
                        try:
                            if inp.is_visible(timeout=1000):
                                placeholder = inp.get_attribute("placeholder") or ""
                                name = inp.get_attribute("name") or ""
                                
                                if any(keyword in placeholder.lower() or keyword in name.lower() 
                                       for keyword in ["otp", "code", "verify", "confirm"]):
                                    print(f"[✓] OTP input field found")
                                    inp.fill(otp_code)
                                    time.sleep(1)
                                    
                                    # Submit
                                    try:
                                        submit_btn = page_ig.get_by_role("button", name="Submit").first
                                        submit_btn.click()
                                        print("[✓] OTP submitted!")
                                        time.sleep(5)
                                    except:
                                        print("[!] Submit button tidak ditemukan")
                                    
                                    break
                        except:
                            pass
                    
                    page_ig.screenshot(path="ig_otp_submitted.png")
                    
                    # Check result
                    final_url = page_ig.url
                    print(f"\n[RESULT] Final URL: {final_url}")
                    
                    if "instagram.com/" in final_url and "emailsignup" not in final_url:
                        print("[✓✓✓] SUCCESS! Redirect ke Instagram main page")
                    else:
                        print("[!] Masih di signup page - OTP mungkin salah atau timeout")
                    
                except Exception as e:
                    print(f"[-] Error input OTP: {e}")
            
            else:
                print("\n[!] Tidak bisa input OTP karena tidak ditemukan di Gmail")
            
            print("\n" + "=" * 60)
            print("[+] Screenshots saved:")
            print("  - ig_after_submit.png")
            print("  - gmail_inbox_before.png")
            print("  - gmail_otp_search.png")
            print("  - ig_otp_submitted.png")
            
        except Exception as e:
            print(f"\n[✗] ERROR: {e}")
            import traceback
            traceback.print_exc()
        finally:
            browser.close()

if __name__ == "__main__":
    test_full_signup_with_otp()
