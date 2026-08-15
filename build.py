#!/usr/bin/env python3
"""
Build menu tinh Cau Go: PDF -> anh WebP responsive + index.html tinh.

Cach dung:
    python3 build.py                      # dung source/menu.pdf
    python3 build.py duong-dan/khac.pdf

Yeu cau: poppler-utils (pdftoppm) va Pillow
    sudo apt install poppler-utils
    pip install Pillow
"""

import base64
import glob
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "source", "menu.pdf")
PAGES_URL = "pages-v2"   # doi ten moi khi thay menu lon, de cat cache cu
PAGES_DIR = os.path.join(ROOT, PAGES_URL)
SECTIONS_FILE = os.path.join(ROOT, "sections.json")
OUT_HTML = os.path.join(ROOT, "index.html")

# --- Cau hinh chat luong -------------------------------------------------
# Cac trang KHONG dua len web (so trang trong file PDF, bat dau tu 1).
# Vi du trang dan in thu, trang trang, trang noi bo.
SKIP_PAGES = [37]

# Anh bia ghep them, nam ngoai file PDF. Duong dan tuong doi voi thu muc nay.
# De None neu khong dung.
COVER_FRONT = "covers/cover-front.png"   # chen truoc trang 1
COVER_BACK = "covers/cover-back.png"     # chen sau trang cuoi

# Cat vien: anh xuat tu phan mem thiet ke hay co 1px ban trong suot o
# canh phai va canh duoi. Khong cat se thanh vach trang mo.
CROP_RIGHT_PX = 1
CROP_BOTTOM_PX = 1

RENDER_DPI = 150      # do phan giai raster goc; 150 la du cho man hinh retina o 900px
WIDTHS = [800, 1400]  # 800 cho dien thoai, 1400 cho desktop/retina
QUALITY = {800: 72, 1400: 76}
LQIP_WIDTH = 20       # anh mo sieu nho nhung inline base64 lam placeholder

# --- Thong tin lien he ---------------------------------------------------
BRAND = "Cầu Gỗ"
BRAND_SUB = "Vietnamese Cuisine"
PHONE_DISPLAY = "0838 332 688"
ADDRESS = "Tầng 4-5-6-7, số 9 Đinh Tiên Hoàng (hoặc 73 Cầu Gỗ), P. Hoàn Kiếm, Hà Nội"
EMAIL = "reservation@cgglobal.com.vn"
PHONE_TEL = "+84838332688"
MESSENGER = "https://m.me/265621643615001"
SITE_TITLE = "Thực đơn À La Carte 2026 — Cầu Gỗ Vietnamese Cuisine"
SITE_DESC = (
    "Thực đơn à la carte 2026 của Cầu Gỗ Vietnamese Cuisine — "
    "ẩm thực Việt ba miền bên hồ Hoàn Kiếm, Hà Nội."
)


def run(cmd):
    subprocess.run(cmd, check=True)


def render_pages(pdf_path, workdir):
    print(f"→ Raster hoá {pdf_path} ở {RENDER_DPI} DPI …")
    run(["pdftoppm", "-png", "-r", str(RENDER_DPI), pdf_path, os.path.join(workdir, "p")])
    files = sorted(glob.glob(os.path.join(workdir, "p-*.png")))
    if not files:
        sys.exit("Không raster được trang nào. Kiểm tra lại đường dẫn PDF.")
    print(f"  {len(files)} trang trong PDF.")
    if SKIP_PAGES:
        files = [f for i, f in enumerate(files, start=1) if i not in SKIP_PAGES]
        print(f"  Bỏ qua trang: {', '.join(map(str, SKIP_PAGES))} → còn {len(files)} trang.")

    for label, rel, where in (("bìa trước", COVER_FRONT, 0), ("bìa sau", COVER_BACK, None)):
        if not rel:
            continue
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            sys.exit(f"Không thấy ảnh {label}: {path}")
        files.insert(0, path) if where == 0 else files.append(path)
        print(f"  Ghép {label}: {os.path.basename(path)}")

    print(f"  Tổng cộng {len(files)} trang.")
    return files


def flatten(path):
    """Mo anh, bo kenh alpha tren nen trang, cat vien loi export."""
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if CROP_RIGHT_PX or CROP_BOTTOM_PX:
        im = im.crop((0, 0, im.width - CROP_RIGHT_PX, im.height - CROP_BOTTOM_PX))
    return im


def lqip(im):
    """Anh mo 20px -> data URI. Hien ngay khi HTML tai xong, khong ton request."""
    w = LQIP_WIDTH
    t = im.resize((w, max(1, round(im.height * w / im.width))), Image.LANCZOS)
    buf = io.BytesIO()
    t.save(buf, "WEBP", quality=35)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def build_images(files):
    if os.path.isdir(PAGES_DIR):
        shutil.rmtree(PAGES_DIR)
    for w in WIDTHS:
        os.makedirs(os.path.join(PAGES_DIR, f"w{w}"), exist_ok=True)

    meta, total = [], {w: 0 for w in WIDTHS}
    for i, f in enumerate(files, start=1):
        num = f"{i:02d}"
        im = flatten(f)
        for w in WIDTHS:
            h = round(im.height * w / im.width)
            out = os.path.join(PAGES_DIR, f"w{w}", f"{num}.webp")
            im.resize((w, h), Image.LANCZOS).save(out, "WEBP", quality=QUALITY[w], method=6)
            total[w] += os.path.getsize(out)
        meta.append({
            "n": num,
            "w": WIDTHS[-1],
            "h": round(im.height * WIDTHS[-1] / im.width),
            "lqip": lqip(im),
        })
        print(f"  trang {num} ✓", end="\r")

    print("\n→ Dung lượng bộ ảnh:")
    for w in WIDTHS:
        mb = total[w] / 1024 / 1024
        print(f"   w{w}: {mb:.2f} MB  (trung bình {total[w]/len(files)/1024:.0f} KB/trang)")
    return meta


def load_sections(n_pages):
    if os.path.exists(SECTIONS_FILE):
        with open(SECTIONS_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    return {"1": "Mở đầu"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def build_html(meta, sections):
    srcset = lambda n: f"{PAGES_URL}/w800/{n}.webp 800w, {PAGES_URL}/w1400/{n}.webp 1400w"
    sizes = "(max-width: 940px) 100vw, 900px"

    figures = []
    for i, p in enumerate(meta, start=1):
        n = p["n"]
        label = sections.get(str(i))
        anchor = f' id="s{i}"' if label else ""
        eager = i <= 2
        attrs = (
            'loading="eager" fetchpriority="high" decoding="sync"'
            if eager else
            'loading="lazy" decoding="async"'
        )
        figures.append(
            f'<figure class="pg"{anchor} data-page="{i}" '
            f'style="background-image:url({p["lqip"]})">'
            f'<img src="{PAGES_URL}/w800/{n}.webp" srcset="{srcset(n)}" sizes="{sizes}" '
            f'width="{p["w"]}" height="{p["h"]}" {attrs} '
            f'alt="Thực đơn Cầu Gỗ — trang {i}"></figure>'
        )

    nav = "".join(
        f'<a href="#s{i}">{esc(label)}</a>'
        for i, label in sorted(((int(k), v) for k, v in sections.items()))
    )

    first = meta[0]["n"]
    return TEMPLATE.format(
        title=esc(SITE_TITLE), desc=esc(SITE_DESC), brand=esc(BRAND),
        brand_sub=esc(BRAND_SUB), phone_display=esc(PHONE_DISPLAY),
        address=esc(ADDRESS), email=esc(EMAIL),
        phone_tel=PHONE_TEL, messenger=MESSENGER, total=len(meta),
        first=first, srcset_first=srcset(first), sizes=sizes, pages_url=PAGES_URL,
        figures="\n".join(figures), nav=nav,
    )


TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#12100D">
<meta property="og:type" content="restaurant.menu">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{pages_url}/w1400/{first}.webp">
<link rel="preload" as="image" href="{pages_url}/w800/{first}.webp"
      imagesrcset="{srcset_first}" imagesizes="{sizes}" fetchpriority="high">
<style>
*,*::before,*::after{{box-sizing:border-box}}
:root{{
  --ink:#12100D; --ink-2:#1C1915; --paper:#F2EDE3;
  --jade:#5C7355; --jade-hi:#6E8865; --line:rgba(242,237,227,.14);
  --bar:calc(56px + env(safe-area-inset-bottom));
  --sans:"Segoe UI",Roboto,-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;
}}
html{{scroll-behavior:smooth;scroll-padding-top:52px;-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--ink);color:var(--paper);font-family:var(--sans);
  -webkit-font-smoothing:antialiased;overflow-x:hidden}}
a{{color:inherit;text-decoration:none}}
:focus-visible{{outline:2px solid var(--jade-hi);outline-offset:3px}}

/* ---- thanh tien do doc ---- */
#bar{{position:fixed;inset:0 auto auto 0;height:2px;width:0;background:var(--jade-hi);
  z-index:60;transition:width .1s linear}}

/* ---- header ---- */
header{{position:sticky;top:0;z-index:50;display:flex;align-items:center;gap:12px;
  padding:10px 16px;background:rgba(18,16,13,.82);
  -webkit-backdrop-filter:saturate(160%) blur(12px);backdrop-filter:saturate(160%) blur(12px);
  border-bottom:1px solid var(--line)}}
.mark{{font-size:15px;letter-spacing:.18em;text-transform:uppercase;font-weight:600;white-space:nowrap}}
.mark span{{display:block;font-size:9px;letter-spacing:.24em;opacity:.5;font-weight:400;margin-top:2px}}
#count{{margin-left:auto;font-variant-numeric:tabular-nums;font-size:12px;letter-spacing:.08em;
  opacity:.55;white-space:nowrap}}

/* ---- dieu huong chuong ---- */
nav{{position:sticky;top:52px;z-index:49;display:flex;gap:6px;overflow-x:auto;
  padding:8px 16px;background:rgba(18,16,13,.82);
  -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
  border-bottom:1px solid var(--line);scrollbar-width:none;-webkit-overflow-scrolling:touch}}
nav::-webkit-scrollbar{{display:none}}
nav a{{flex:0 0 auto;font-size:12px;letter-spacing:.04em;padding:6px 12px;border-radius:999px;
  border:1px solid var(--line);opacity:.72;transition:opacity .2s,border-color .2s,background .2s}}
nav a:hover,nav a:focus-visible{{opacity:1;border-color:var(--jade-hi);background:rgba(110,136,101,.16)}}

/* ---- cac trang menu ---- */
main{{max-width:900px;margin:0 auto;padding:0 0 calc(var(--bar) + 24px)}}
.pg{{margin:0;background-size:cover;background-position:center;background-color:var(--ink-2)}}
.pg + .pg{{margin-top:10px}}
.pg img{{display:block;width:100%;height:auto;opacity:0;transition:opacity .45s ease}}
.pg img.on,.pg img[data-eager]{{opacity:1}}
@media (min-width:940px){{
  main{{padding:20px 0 40px}}
  .pg{{border-radius:3px;overflow:hidden}}
  .pg + .pg{{margin-top:20px}}
}}

/* ---- thanh hanh dong ---- */
footer{{max-width:900px;margin:0 auto;padding:26px 20px 8px;text-align:center;
  font-size:12.5px;line-height:1.9;opacity:.6}}
footer strong{{display:block;font-size:12px;letter-spacing:.16em;text-transform:uppercase;
  color:var(--jade-hi);opacity:.95;margin-bottom:7px}}
footer a{{border-bottom:1px solid var(--line)}}

.cta{{position:fixed;left:0;right:0;bottom:0;z-index:55;display:flex;gap:10px;
  padding:8px 14px calc(8px + env(safe-area-inset-bottom));
  background:rgba(18,16,13,.9);
  -webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);
  border-top:1px solid var(--line)}}
.cta a{{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;height:44px;
  border-radius:999px;font-size:14.5px;font-weight:600;letter-spacing:.02em;
  transition:transform .15s ease,background .2s ease}}
.cta a:active{{transform:scale(.975)}}
.book{{background:var(--jade);color:#fff}}
.book:hover{{background:var(--jade-hi)}}
.msg{{border:1px solid rgba(242,237,227,.42);color:var(--paper)}}
.msg:hover{{background:rgba(242,237,227,.1)}}
.cta svg{{width:17px;height:17px;flex:0 0 auto;fill:currentColor}}
@media (min-width:940px){{
  .cta{{left:auto;right:24px;bottom:24px;width:auto;flex-direction:column;padding:0;
    background:none;backdrop-filter:none;border:0}}
  .cta a{{width:172px;height:46px;box-shadow:0 6px 24px rgba(0,0,0,.5)}}
  .msg{{background:rgba(18,16,13,.92)}}
  main{{padding-bottom:40px}}
}}
@media (prefers-reduced-motion:reduce){{
  html{{scroll-behavior:auto}}
  *{{transition-duration:.01ms !important}}
}}
</style>
</head>
<body>
<div id="bar"></div>

<header>
  <div class="mark">{brand}<span>{brand_sub}</span></div>
  <div id="count">01 / {total}</div>
</header>

<nav aria-label="Chương mục thực đơn">{nav}</nav>

<main id="menu">
{figures}
</main>

<footer>
  <strong>{brand} {brand_sub}</strong>
  {address}<br>
  <a href="mailto:{email}">{email}</a> · <a href="tel:{phone_tel}">{phone_display}</a>
</footer>

<div class="cta">
  <a class="book" href="tel:{phone_tel}" aria-label="Gọi đặt bàn {phone_display}">
    <svg viewBox="0 0 24 24"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.4.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 0 1 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.4 0 .7-.2 1l-2.3 2.2z"/></svg>
    Đặt bàn
  </a>
  <a class="msg" href="{messenger}" target="_blank" rel="noopener" aria-label="Nhắn tin qua Messenger">
    <svg viewBox="0 0 24 24"><path d="M12 2C6.3 2 2 6.2 2 11.8c0 3 1.3 5.6 3.5 7.4v3.6l3.2-1.8c.9.3 1.8.4 2.8.4 5.7 0 10-4.2 10-9.8S17.7 2 12 2zm1 13.2-2.6-2.7-5 2.7 5.5-5.8 2.6 2.7 4.9-2.7-5.4 5.8z"/></svg>
    Nhắn tin
  </a>
</div>

<script>
(function(){{
  var bar=document.getElementById('bar'),count=document.getElementById('count'),
      total={total},pages=document.querySelectorAll('.pg'),cur=0,tick=false;

  // hien anh muot khi tai xong, khong nhay layout
  document.querySelectorAll('.pg img').forEach(function(img){{
    if(img.complete) img.classList.add('on');
    else img.addEventListener('load',function(){{img.classList.add('on')}},{{once:true}});
  }});

  // dem trang dang xem
  if('IntersectionObserver' in window){{
    var io=new IntersectionObserver(function(es){{
      es.forEach(function(e){{
        if(e.isIntersecting){{
          var n=+e.target.dataset.page;
          if(n!==cur){{cur=n;count.textContent=String(n).padStart(2,'0')+' / '+total;}}
        }}
      }});
    }},{{rootMargin:'-45% 0px -45% 0px'}});
    pages.forEach(function(p){{io.observe(p)}});
  }}

  // thanh tien do
  function draw(){{
    var h=document.documentElement.scrollHeight-window.innerHeight;
    bar.style.width=(h>0?(window.scrollY/h)*100:0)+'%';
    tick=false;
  }}
  addEventListener('scroll',function(){{
    if(!tick){{requestAnimationFrame(draw);tick=true;}}
  }},{{passive:true}});
  draw();
}})();
</script>
</body>
</html>
"""


def main():
    if not os.path.exists(SRC_PDF):
        sys.exit(f"Không thấy file PDF: {SRC_PDF}")
    with tempfile.TemporaryDirectory() as wd:
        files = render_pages(SRC_PDF, wd)
        meta = build_images(files)
    sections = load_sections(len(meta))
    with open(OUT_HTML, "w", encoding="utf-8") as fh:
        fh.write(build_html(meta, sections))
    print(f"→ Đã ghi {OUT_HTML} ({len(meta)} trang, {len(sections)} chương)")
    print("\nXong. Chạy tiếp:  git add -A && git commit -m 'update menu' && git push")


if __name__ == "__main__":
    main()
