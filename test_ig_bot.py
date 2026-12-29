import pytest
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ig_bot


def test_generate_random_username():
    """Test that generate_random_username creates valid usernames from emails."""
    email = "test.user123@gmail.com"
    username = ig_bot.generate_random_username(email)
    assert isinstance(username, str)
    assert len(username) > 0
    assert "@" not in username


def test_generate_random_birthday():
    """Test that generate_random_birthday returns a valid dict with day/month/year."""
    bday = ig_bot.generate_random_birthday()
    assert isinstance(bday, dict)
    assert "day" in bday
    assert "month" in bday
    assert "year" in bday
    
    year = int(bday["year"])
    month = int(bday["month"])
    day = int(bday["day"])
    
    assert 1985 <= year <= 2002, f"Year {year} out of range 1985-2002"
    assert 1 <= month <= 12, f"Month {month} out of range 1-12"
    assert 1 <= day <= 28, f"Day {day} out of range 1-28"


def test_proxy_loading_and_rotation():
    """Test proxy loading and rotation logic."""
    proxy_content = "proxy1:8080\nproxy2:3128\nproxy3:8888"
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as tmp:
        tmp.write(proxy_content)
        proxy_file = tmp.name
    
    try:
        ig_bot.load_proxies(proxy_file)
        assert len(ig_bot.PROXIES) == 3, f"Expected 3 proxies, got {len(ig_bot.PROXIES)}"
        assert ig_bot.get_proxy() == "proxy1:8080"
        
        ig_bot.ACCOUNT_COUNT = 0
        assert (ig_bot.ACCOUNT_COUNT // 3) % len(ig_bot.PROXIES) == 0
        
        ig_bot.ACCOUNT_COUNT = 3
        assert (ig_bot.ACCOUNT_COUNT // 3) % len(ig_bot.PROXIES) == 1
    finally:
        os.unlink(proxy_file)


def test_get_proxy_rotation_cycle():
    """Test that proxy cycles through all available proxies."""
    ig_bot.PROXIES = ["proxy_a", "proxy_b", "proxy_c"]
    ig_bot.ACCOUNT_COUNT = 0
    
    results = []
    for i in range(9):  # 0..8, no wrap-around
        results.append(ig_bot.get_proxy())
        ig_bot.ACCOUNT_COUNT += 1
    
    # Rotation logic: (ACCOUNT_COUNT // ROTATION_LIMIT) % len(PROXIES)
    # ROTATION_LIMIT = 3
    # So: 0,1,2 → proxy_a (index 0); 3,4,5 → proxy_b (index 1); 6,7,8 → proxy_c (index 2)
    assert results[0] == "proxy_a"   # ACCOUNT_COUNT=0
    assert results[1] == "proxy_a"   # ACCOUNT_COUNT=1
    assert results[2] == "proxy_a"   # ACCOUNT_COUNT=2
    assert results[3] == "proxy_b"   # ACCOUNT_COUNT=3
    assert results[4] == "proxy_b"   # ACCOUNT_COUNT=4
    assert results[5] == "proxy_b"   # ACCOUNT_COUNT=5
    assert results[6] == "proxy_c"   # ACCOUNT_COUNT=6
    assert results[7] == "proxy_c"   # ACCOUNT_COUNT=7
    assert results[8] == "proxy_c"   # ACCOUNT_COUNT=8


if __name__ == "__main__":
    pytest.main()
