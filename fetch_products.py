"""يجلب المنتجات الرائجة من AliExpress Affiliate API ويحفظها في products.json"""
import os, time, json, hmac, hashlib, requests

APP_KEY = os.environ["AE_APP_KEY"]
APP_SECRET = os.environ["AE_APP_SECRET"]
TRACKING_ID = os.environ["AE_TRACKING_ID"]
SHIP_TO = os.environ.get("AE_SHIP_TO", "SA")   # غيّر الرمز لو أردت دولة شحن أخرى
PER_CATEGORY = int(os.environ.get("PER_CATEGORY", 40))  # عدد المنتجات لكل فئة
PAGES = 2  # كل صفحة حتى 50 منتجًا قبل الفلترة
MIN_RATE = 85  # أقل نسبة تقييم إيجابي مقبولة

# (المعرّف، الاسم، الأيقونة، كلمة البحث بالإنجليزية)
CATEGORIES = [
    ("women", "Women's Fashion", "👗", "women dress"),
    ("winter", "Winter Coats", "🧥", "women winter jacket coat"),
    ("men", "Men's Fashion", "👔", "men clothing"),
    ("shoes", "Shoes", "👟", "sneakers shoes"),
    ("bags", "Bags", "👜", "handbag backpack"),
    ("watches", "Watches", "⌚", "wrist watch"),
    ("jewelry", "Jewelry", "💍", "jewelry necklace"),
    ("phone", "Phone Accessories", "📱", "phone case accessories"),
    ("electronics", "Electronics", "🎧", "wireless earbuds gadgets"),
    ("home", "Home & Kitchen", "🏠", "kitchen home organizer"),
    ("beauty", "Beauty", "💄", "beauty skincare makeup"),
    ("kids", "Kids & Baby", "🧸", "baby kids clothes"),
    ("sports", "Sports & Outdoor", "🏋️", "sports fitness outdoor"),
    ("car", "Car Accessories", "🚗", "car accessories"),
    ("tools", "Tools", "🔧", "tools hardware"),
    ("pets", "Pet Supplies", "🐾", "pet supplies"),
]

def sign(params):
    s = "".join(f"{k}{params[k]}" for k in sorted(params))
    return hmac.new(APP_SECRET.encode(), s.encode(), hashlib.sha256).hexdigest().upper()

def query(keywords, page=1):
    p = {
        "app_key": APP_KEY, "method": "aliexpress.affiliate.product.query",
        "sign_method": "sha256", "timestamp": str(int(time.time() * 1000)),
        "keywords": keywords, "page_no": str(page), "page_size": "50",
        "sort": "LAST_VOLUME_DESC", "target_currency": "USD",
        "target_language": "EN", "ship_to_country": SHIP_TO,
        "tracking_id": TRACKING_ID,
        "fields": "product_id,product_title,product_main_image_url,target_sale_price,"
                  "target_original_price,discount,evaluate_rate,lastest_volume,promotion_link",
    }
    p["sign"] = sign(p)
    r = requests.post("https://api-sg.aliexpress.com/sync", data=p, timeout=40)
    r.raise_for_status()
    data = r.json()
    try:
        return data["aliexpress_affiliate_product_query_response"]["resp_result"]["result"]["products"]["product"]
    except KeyError:
        print("رد غير متوقع:", json.dumps(data)[:400])
        return []

def details(ids):
    p = {
        "app_key": APP_KEY, "method": "aliexpress.affiliate.productdetail.get",
        "sign_method": "sha256", "timestamp": str(int(time.time() * 1000)),
        "product_ids": ",".join(ids), "target_currency": "USD", "target_language": "EN",
        "country": SHIP_TO, "tracking_id": TRACKING_ID,
        "fields": "product_id,product_small_image_urls,product_video_url,"
                  "first_level_category_name,second_level_category_name,shop_id,shop_url",
    }
    p["sign"] = sign(p)
    r = requests.post("https://api-sg.aliexpress.com/sync", data=p, timeout=40)
    r.raise_for_status()
    try:
        return r.json()["aliexpress_affiliate_productdetail_get_response"]["resp_result"]["result"]["products"]["product"]
    except KeyError:
        return []

def rate(v):
    try: return float(str(v).replace("%", ""))
    except ValueError: return 0

out, seen = [], set()
for cid, name, icon, kw in CATEGORIES:
    n = 0
    try:
        items = [x for pg in range(1, PAGES + 1) for x in query(kw, pg)]
    except Exception as e:
        print("فشل", cid, e); continue
    for it in items:
        pid = str(it.get("product_id"))
        if pid in seen or not it.get("promotion_link") or rate(it.get("evaluate_rate")) < MIN_RATE:
            continue
        seen.add(pid); n += 1
        out.append({
            "id": pid, "cat": cid, "title": it["product_title"],
            "img": it["product_main_image_url"],
            "price": it.get("target_sale_price"), "old": it.get("target_original_price"),
            "discount": it.get("discount"), "rating": it.get("evaluate_rate"),
            "sold": it.get("lastest_volume", 0), "url": it["promotion_link"],
        })
        if n >= PER_CATEGORY: break
    print(cid, n)
    time.sleep(1)

det = {}
for i in range(0, len(out), 20):  # حتى 20 منتجًا في الطلب الواحد
    try:
        for d in details([x["id"] for x in out[i:i + 20]]):
            im = d.get("product_small_image_urls") or {}
            im = im.get("string", []) if isinstance(im, dict) else im
            det[str(d["product_id"])] = {
                "images": im, "video": d.get("product_video_url"),
                "cat1": d.get("first_level_category_name"), "cat2": d.get("second_level_category_name"),
                "shop_id": d.get("shop_id"), "shop_url": d.get("shop_url"),
            }
    except Exception as e:
        print("فشل جلب التفاصيل", e)
    time.sleep(1)
if det:
    json.dump(det, open("details.json", "w", encoding="utf-8"), ensure_ascii=False)

if out:  # لا نستبدل الملف القديم إن فشل الجلب بالكامل
    json.dump({
        "updated": time.strftime("%Y-%m-%d"),
        "categories": [{"id": c[0], "name": c[1], "icon": c[2]} for c in CATEGORIES],
        "products": out,
    }, open("products.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("تم حفظ", len(out), "منتج")
