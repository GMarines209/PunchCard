import cache
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
import datetime, glob, os, qrcode, io
from dotenv import load_dotenv

load_dotenv()
server = os.environ.get("RENDER_BASE_URL", "http://127.0.0.1:5000").rstrip("/")

def render_and_save(page,fighter_id,stat_page, out_path):
    page.goto(f"{server}/render?id={fighter_id}&type={stat_page}&view=pi")
    page.wait_for_selector(".screen")
    page.evaluate("document.fonts.ready")
    # waits for image to load if it has one so theres no messy screenshots 
    page.wait_for_function(
        """() => {
            const img = document.querySelector('.portrait .image');
            return !img || (img.complete && img.naturalWidth > 0) || img.style.display === 'none';
        }""",
        timeout=5000,
    )
    page.locator(".screen").screenshot(path=out_path)

def stale_check(fighter_id):
    stats = cache.get_stats(fighter_id)
    if not stats or not stats.get("lastChecked"):
        return 1
    fighter_date = datetime.datetime.fromisoformat(stats["lastChecked"])

    for stat_page in ["physical", "striking", "grappling"]:

        file_String = glob.glob(f"renders/{fighter_id}_{stat_page}_*.png")
        if not file_String:
            return 1
        if file_String:
            newest = max(file_String)
            date_string = newest.rsplit("_", 1)[1].removesuffix(".png")
            file_date = datetime.datetime.fromisoformat(date_string)
            if file_date < fighter_date:
                return 1 # if the rendering is older than the last checked, regen them

    return 0

def del_stale(fighter_id):

    for stat_page in ["physical", "striking", "grappling"]:
        file_String = glob.glob(f"renders/{fighter_id}_{stat_page}_*.png")
        for path in file_String:
            os.remove(path)

def render_qr(url):
    qr_obj = qrcode.QRCode(border=4, box_size=6)
    qr_obj.add_data(url)
    qr_obj.make(fit=True)

    qr_img = qr_obj.make_image(fill_color="black", back_color="white").convert("RGB")
    qr_img = qr_img.resize((180, 180), resample=Image.Resampling.NEAREST)

    card = Image.new("RGB", (240, 320), "#111214")
    card.paste(qr_img, (30, 45))

    draw = ImageDraw.Draw(card)
    draw.text((120, 22), "PUNCHCARD", fill="#f4f4f4", anchor="mm")
    draw.text((120, 255), "Scan to open dashboard", fill="#E24B4A", anchor="mm")
    draw.text((120, 278), url, fill="#f4f4f4", anchor="mm")

    buf = io.BytesIO()
    card.save(buf,format="PNG")
    buf.seek(0)
    return buf




def main(fighter_id):
    time = datetime.datetime.today().strftime("%Y%m%dT%H%M%S")
    os.makedirs("renders", exist_ok=True)

    if (stale_check(fighter_id) == 1):
        del_stale(fighter_id) # delete old renders

        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 240, "height": 320}, device_scale_factor=1)
            try:
                for stat_page in ["physical", "striking", "grappling"]:
                    render_and_save(page,fighter_id,stat_page, f"renders/{fighter_id}_{stat_page}_{time}.png") # save the new ones
            finally:
                browser.close()
        print(f"Saved 3 renders for {fighter_id}")