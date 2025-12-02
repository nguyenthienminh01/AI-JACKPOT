# Phân tích việc sử dụng Proxy trong Crawling

## Ngày phân tích: 2025-11-25

## Kết luận: ❌ PROXY KHÔNG ĐƯỢC SỬ DỤNG

Mặc dù đã có cấu hình proxy đầy đủ, nhưng code hiện tại **KHÔNG thực sự sử dụng proxy** khi crawling.

---

## Chi tiết phân tích

### 1. Cấu hình Proxy (✅ Có)

**File**: `configs/vn_crawling_config.json`

```json
{
  "anti_bot": {
    "enabled": true,
    "proxy_support": true,
    "proxies": [
      {
        "name": "minhdev2022",
        "country": "Vietnam",
        "ip": "118.71.77.187",
        "port": 34782,
        "username": "muaproxy692510ab194ef",
        "password": "x9htjwncc52weka1",
        "type": "HTTPS",
        "enabled": true
      }
    ]
  }
}
```

**Trạng thái**: ✅ Proxy được cấu hình đầy đủ và enabled

---

### 2. Function đọc Proxy Config (✅ Có)

**File**: `vn_crawling/src/fetch_investing.py`

**Function**: `get_proxy_config(config: dict) -> dict`

```python
def get_proxy_config(config: dict) -> dict:
    """Get proxy configuration from config"""
    anti_bot = config.get('anti_bot', {})
    
    if not anti_bot.get('proxy_support', False):
        return None
    
    proxies = anti_bot.get('proxies', [])
    enabled_proxies = [p for p in proxies if p.get('enabled', False)]
    
    if not enabled_proxies:
        return None
    
    # Return first enabled proxy (can be enhanced for rotation)
    proxy = enabled_proxies[0]
    
    return {
        'server': f"http://{proxy['ip']}:{proxy['port']}",
        'username': proxy['username'],
        'password': proxy['password']
    }
```

**Trạng thái**: ✅ Function có sẵn và hoạt động đúng

---

### 3. Function Crawling hỗ trợ Proxy (✅ Có)

**File**: `vn_crawling/src/fetch_investing.py`

**Function**: `fetch_stock_data(..., proxy_config: dict = None)`

```python
async def fetch_stock_data(symbol: str, symbol_to_code: dict, api_base: str, interval: str,
                          save_to_file: bool = False, use_database: bool = False,
                          database_config: dict = None, proxy_config: dict = None):
    ...
    # Add proxy if configured
    if proxy_config:
        context_options['proxy'] = proxy_config
        print(f"[PROXY] Using proxy: {proxy_config['server']}")
    
    context = await browser.new_context(**context_options)
    ...
```

**Trạng thái**: ✅ Function hỗ trợ proxy parameter

---

### 4. Vấn đề: Function chính KHÔNG sử dụng Proxy (❌ THIẾU)

**File**: `vn_crawling/src/fetch_investing.py`

**Function**: `run_fetch_investing()`

**Dòng 363-473**: Function này gọi `fetch_stock_data()` nhưng **KHÔNG**:
1. Gọi `get_proxy_config()` để lấy cấu hình proxy
2. Truyền `proxy_config` vào `fetch_stock_data()`

```python
async def run_fetch_investing(config_path: str, symbols: list, save_to_file: bool = True, 
                           use_database: bool = False, database_config: dict = None, 
                           batch_size: int = 100) -> bool:
    config = load_config(config_path)
    ...
    # ❌ THIẾU: Không gọi get_proxy_config(config)
    
    for idx, symbol in enumerate(shuffled_symbols):
        result = await fetch_stock_data(
            symbol, symbol_to_code, api_base, interval,
            save_to_file=save_to_file,
            use_database=use_database and db_initialized,
            database_config=database_config
            # ❌ THIẾU: proxy_config=proxy_config
        )
```

**Trạng thái**: ❌ Proxy config KHÔNG được load và truyền vào

---

## Tóm tắt

| Thành phần | Trạng thái | Ghi chú |
|-----------|-----------|---------|
| Config proxy | ✅ Có | File config có proxy đầy đủ |
| Function `get_proxy_config()` | ✅ Có | Đọc proxy từ config |
| Function `fetch_stock_data()` hỗ trợ proxy | ✅ Có | Có parameter `proxy_config` |
| **Sử dụng proxy trong thực tế** | ❌ **KHÔNG** | **Không gọi và truyền proxy_config** |

---

## Khuyến nghị

Để sử dụng proxy, cần sửa function `run_fetch_investing()`:

1. Load proxy config từ file config
2. Truyền proxy_config vào fetch_stock_data()

```python
async def run_fetch_investing(...):
    config = load_config(config_path)
    ...
    
    # ✅ THÊM: Load proxy config
    proxy_config = get_proxy_config(config)
    if proxy_config:
        print(f"[PROXY] Proxy enabled: {proxy_config['server']}")
    else:
        print("[PROXY] No proxy configured")
    
    for idx, symbol in enumerate(shuffled_symbols):
        result = await fetch_stock_data(
            symbol, symbol_to_code, api_base, interval,
            save_to_file=save_to_file,
            use_database=use_database and db_initialized,
            database_config=database_config,
            proxy_config=proxy_config  # ✅ THÊM: Truyền proxy config
        )
```

---

## Kết luận cuối cùng

**Bạn chỉ config mà KHÔNG thực sự sử dụng proxy.** Code cần được sửa để thực sự sử dụng proxy khi crawling.
