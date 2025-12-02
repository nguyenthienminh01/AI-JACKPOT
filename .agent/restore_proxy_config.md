# Hướng dẫn thêm Proxy Config vào vn_crawling_config.json

## Vấn đề

Khi restore file config bằng `git checkout`, proxy config của bạn bị mất.

## Giải pháp

Mở file `d:\AI-Trader-main\configs\vn_crawling_config.json` và tìm dòng:

```json
"proxy_support": false,
"proxies": [],
```

Thay thế bằng:

```json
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
    "enabled": true,
    "weight": 1,
    "max_failures": 3,
    "current_failures": 0,
    "last_used": null,
    "expiry_time": 1764123182
  }
],
```

## Vị trí chính xác

Tìm section `"anti_bot"` (khoảng dòng 1032-1050), sửa 2 dòng:
- Dòng `"proxy_support": false,` → `"proxy_support": true,`
- Dòng `"proxies": [],` → thay bằng array proxy ở trên

## Lưu ý

- Đảm bảo dấu phẩy `,` đúng chỗ
- Không để thừa hoặc thiếu dấu ngoặc `{` `}`
- Sau khi sửa, kiểm tra JSON hợp lệ

## Hoặc dùng interval 70 phút

Nếu bạn đã sửa interval thành 70 phút, nhớ sửa lại:

```json
"crawling": {
  "interval_minutes": 70,
  ...
}
```
