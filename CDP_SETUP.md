# Instagram Bot - CDP Setup (Chrome Remote Debugging)

## Masalah yang Diperbaiki

**Sebelumnya:** Bot launch Chrome baru → tidak ada session Instagram → OTP tidak terkirim  
**Sekarang:** Bot connect ke Chrome Profile 10 yang sudah login → cookies tersimpan → OTP terkirim normal

## Cara Setup & Jalankan

### Step 1: Launch Chrome dengan Remote Debugging (Windows Git Bash)

```bash
# Pastikan tidak ada Chrome instance lain yang running
taskkill /IM chrome.exe /F 2>/dev/null || true

# Launch Chrome Profile 10 dengan remote debugging port 9223
start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" `
  --remote-debugging-port=9223 `
  --user-data-dir="C:\Users\ASUSVIVOBOOK14X\AppData\Local\Google\Chrome\User Data" `
  --profile-directory="Profile 10" `
  --no-first-run `
  --no-default-browser-check
```

**Tunggu 3-5 detik sampai Chrome fully loaded.**

### Step 2: Verifikasi CDP Connection (opsional)

```bash
curl http://localhost:9223/json/version
# Jika berhasil, akan keluar JSON dengan Chrome version
```

### Step 3: Login Instagram di Profile 10 (Manual - sekali saja)

1. Buka Instagram di Chrome yang baru launch: `https://www.instagram.com/`
2. Login dengan akun Instagram
3. Jangan tutup Chrome (biarkan running di background)

### Step 4: Modifikasi ig_bot.py

Ubah di line ~19:

```python
# --- KONFIGURASI CDP (Chrome Remote Debugging) ---
USE_CDP = True  # ← UBAH KE True UNTUK GUNAKAN CDP
CDP_URL = "http://localhost:9223"
```

### Step 5: Jalankan Bot

```bash
# Mode interaktif
python ig_bot.py

# Atau langsung command line
python ig_bot.py "gmail@gmail.com" "gmail_app_password" "ig_password" "Full Name" "username_baru"
```

## Apa yang Terjadi Sekarang

1. Bot terhubung ke Chrome Profile 10 (CDP)
2. Pakai cookies yang sudah ada (Instagram session)
3. Gmail juga bisa login dengan cookies yang sudah tersimpan
4. OTP terkirim normal ke Gmail
5. Bot extract OTP dan submit registration

## Troubleshooting

### "Gagal connect ke CDP"

**Penyebab:** Chrome tidak running atau port salah

```bash
# Check apakah Chrome running
netstat -an | findstr :9223
# Jika tidak ada output, Chrome belum launch

# Restart: taskkill + launch ulang
```

### "Chrome langgung tertutup setelah launch"

**Penyebab:** Flag `--profile-directory` salah

```bash
# Cek nama profile yang benar
# Buka Windows Explorer: %APPDATA%\Google\Chrome\User Data
# Lihat folder: Default, Profile 1, Profile 2, Profile 10 dst
# Gunakan nama yang benar (case-sensitive)
```

### "OTP masih tidak terkirim"

**Check:**
1. Gmail di Profile 10 sudah login? 
2. CDP_URL di ig_bot.py benar? (`http://localhost:9223`)
3. Chrome masih running?

```bash
# Test connection manual
curl http://localhost:9223/json/version
```

### "Bot says 'Fallback: Launch browser baru'"

**Artinya:** CDP gagal, bot auto-fallback ke launch baru (tanpa cookies)

**Solusi:** Cek error message sebelumnya, biasanya connection refused atau timeout

## Catatan Penting

- **Chrome harus running** saat bot jalan (jangan ditutup)
- **Port 9223** harus tidak digunakan aplikasi lain
- **Session akan persistent** selama Chrome tetap running
- **Jika Chrome crash**, CDP connection hilang, bot fallback ke launch mode
- **Untuk switch profile**, stop Chrome, launch dengan profile lain

## Performa

| Mode | Kecepatan | Cookies | OTP Status |
|------|-----------|---------|-----------|
| CDP (Profile exist) | Normal | ✓ Preserved | ✓ Terkirim |
| Launch baru | Normal | ✗ Fresh | ✗ Sering gagal |
| Fallback auto | Normal | ✗ Fresh | ✗ Sering gagal |

## Setup Linux / WSL (opsional)

Jika menggunakan Linux atau WSL dan Chrome sudah installed:

```bash
# Launch dengan remote debugging
google-chrome \
  --remote-debugging-port=9223 \
  --user-data-dir=$HOME/.hermes/chrome-debug \
  --no-first-run \
  --no-default-browser-check &

# Cek CDP ready
curl http://localhost:9223/json/version
```

## FAQ

**Q: Apakah password Chrome akan tersimpan di bot?**  
A: Tidak. Bot hanya pakai cookies yang sudah ada di Chrome profile. Credentials tidak dikirim ke bot.

**Q: Bisa ganti profile saat bot running?**  
A: Tidak. Harus restart Chrome dengan profile baru.

**Q: Apa kalo WiFi terputus saat bot running?**  
A: CDP connection hilang, bot fallback ke mode launch baru (tanpa cookies).

**Q: Bisa run 2 bot sekaligus dengan profile berbeda?**  
A: Tidak dengan setup ini. Gunakan profile lain + port berbeda (9224, 9225 dst).
