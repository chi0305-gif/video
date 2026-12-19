# 把 app.html 的素材（校徽、Q 版學生、招生 QR Code）內嵌成單一離線網頁
# 用法：python3 build.py v1  → 成果/職人體驗/職人體驗_v1.html（已存在則拒絕覆蓋）
import base64, io, os, sys
from PIL import Image
import qrcode, qrcode.image.svg

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(ROOT, "siwei", "assets")
URL = "https://www.swsh.hlc.edu.tw/ischool/publish_page/652/"


def data_uri(path, max_h):
    im = Image.open(path).convert("RGBA")
    if im.height > max_h:
        im = im.resize((round(im.width * max_h / im.height), max_h), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def qr_svg():
    img = qrcode.make(URL, image_factory=qrcode.image.svg.SvgPathImage, border=2)
    s = img.to_string(encoding="unicode")
    return s[s.index("<svg"):]


ver = sys.argv[1] if len(sys.argv) > 1 else "dev"
out_dir = os.path.join(ROOT, "成果", "職人體驗")
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(HERE, "_dev.html") if ver == "dev" else os.path.join(out_dir, f"職人體驗_{ver}.html")
if ver != "dev" and os.path.exists(out):
    sys.exit(f"{out} 已存在，請改用新版號，不覆蓋舊檔")
html = open(os.path.join(HERE, "app.html"), encoding="utf-8").read()
html = (html.replace("{{LOGO}}", data_uri(os.path.join(ASSETS, "logo_src.png"), 354))
            .replace("{{GIRL}}", data_uri(os.path.join(ASSETS, "girl.png"), 420))
            .replace("{{BOY}}", data_uri(os.path.join(ASSETS, "boy.png"), 420))
            .replace("{{QR_SVG}}", qr_svg()))
assert "{{" not in html
open(out, "w", encoding="utf-8").write(html)
print(out, f"{len(html)/1024:.0f} KB")
