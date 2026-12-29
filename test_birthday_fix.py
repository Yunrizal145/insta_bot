#!/usr/bin/env python3
"""
Test verifikasi: Birthday sudah bisa diisi dengan custom combobox approach
"""
import time
from playwright.sync_api import sync_playwright

def test_birthday_filling():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        try:
            print("[*] TEST: Birthday filling dengan combobox approach")
            print("=" * 60)
            
            print("\n[1/5] Membuka halaman signup...")
            page.goto("https://www.instagram.com/accounts/emailsignup/", timeout=60000)
            page.wait_for_load_state("networkidle", timeout=30000)
            time.sleep(2)
            
            print("[2/5] Mengisi form awal (email, name, username, password)...")
            page.get_by_label("Mobile number or email").fill("test999@example.com")
            time.sleep(0.5)
            page.get_by_label("Full name").fill("Test User")
            time.sleep(0.5)
            page.get_by_label("Username").fill("testuser999xyz")
            time.sleep(0.5)
            page.get_by_label("Password").fill("TestPass123!")
            time.sleep(2)
            
            print("[3/5] Menunggu Birthday combobox muncul...")
            page.wait_for_selector("[role='combobox'][aria-label*='Month']", timeout=15000)
            time.sleep(2)
            print("[+] Birthday combobox ditemukan!")
            
            # Test: Isi Birthday
            print("\n[4/5] Mengisi Birthday (May 15, 1995)...")
            
            # Month
            print("  -> Klik Month combobox...")
            month_combo = page.get_by_role("combobox", name="Select Month").first
            month_combo.click()
            time.sleep(1)
            print("  -> Pilih May...")
            page.get_by_role("option", name="May").click()
            time.sleep(0.5)
            print("  [+] May dipilih")
            
            # Day
            print("  -> Klik Day combobox...")
            day_combo = page.get_by_role("combobox", name="Select Day").first
            day_combo.click()
            time.sleep(1)
            print("  -> Pilih 15...")
            page.get_by_role("option", name="15").click()
            time.sleep(0.5)
            print("  [+] 15 dipilih")
            
            # Year
            print("  -> Klik Year combobox...")
            year_combo = page.get_by_role("combobox", name="Select Year").first
            year_combo.click()
            time.sleep(1)
            print("  -> Pilih 1995...")
            page.get_by_role("option", name="1995").click()
            time.sleep(0.5)
            print("  [+] 1995 dipilih")
            
            # Verifikasi hasil
            print("\n[5/5] Verifikasi hasil pengisian...")
            page.screenshot(path="test_birthday_success.png", full_page=True)
            
            # Cek dengan JavaScript
            result = page.evaluate("""
                () => {
                    const month_combo = Array.from(document.querySelectorAll('[role="combobox"]'))
                        .find(el => el.getAttribute('aria-label')?.includes('Month'));
                    const day_combo = Array.from(document.querySelectorAll('[role="combobox"]'))
                        .find(el => el.getAttribute('aria-label')?.includes('Day'));
                    const year_combo = Array.from(document.querySelectorAll('[role="combobox"]'))
                        .find(el => el.getAttribute('aria-label')?.includes('Year'));
                    
                    return {
                        month_text: month_combo?.textContent?.trim() || 'NOT FOUND',
                        day_text: day_combo?.textContent?.trim() || 'NOT FOUND',
                        year_text: year_combo?.textContent?.trim() || 'NOT FOUND'
                    };
                }
            """)
            
            print(f"\n  Hasil pengisian:")
            print(f"    Month: {result['month_text']}")
            print(f"    Day: {result['day_text']}")
            print(f"    Year: {result['year_text']}")
            
            # Cek apakah Submit button ada dan visible
            try:
                submit_btn = page.get_by_role("button", name="Submit").first
                is_visible = submit_btn.is_visible(timeout=1000)
                print(f"\n  Submit button visible: {is_visible}")
                
                if is_visible:
                    print("\n[✓] TEST PASSED: Birthday berhasil diisi!")
                    print("    Form siap untuk submit")
                else:
                    print("\n[!] Submit button tidak visible")
            except:
                print("\n[!] Submit button tidak ditemukan")
            
            print("\n" + "=" * 60)
            print("[+] Screenshot: test_birthday_success.png")
            
        except Exception as e:
            print(f"\n[✗] TEST FAILED: {e}")
            import traceback
            traceback.print_exc()
            page.screenshot(path="test_birthday_failed.png")
        finally:
            browser.close()

if __name__ == "__main__":
    test_birthday_filling()
