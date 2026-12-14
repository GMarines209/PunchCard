import requests, time, io, os
from PIL import Image

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

server = os.environ.get("PUNCHCARD_SERVER_URL", "http://127.0.0.1:5000").rstrip("/")

# use single session rather than opening and closing a new one with get every time
session = requests.Session()

poll_time = 5
stat_time = 30

fighter = 0;page_index = 0;last_render = 0
pages = ["physical", "striking", "grappling"]


def create_device():
    from luma.core.interface.serial import spi
    from luma.lcd.device import ili9341

    serial = spi(port=0, device=0, gpio_DC=24, gpio_RST=25)
    return ili9341(serial, rotate=1)

def display_url(device,url):
    try:
        r = session.get(f"{url}", timeout=(5, 25))
        r.raise_for_status()
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        device.display(img)
        return True
    except (requests.exceptions.RequestException, Image.UnidentifiedImageError, OSError) as e:
        print(f"{e}")
        return False

def check_cur():

    try:
        r = session.get(f"{server}/current", timeout=(5, 10),headers={"Accept": "application/json"})
        r.raise_for_status()
        data = r.json()
        return (data["active_fighter_id"], False)
    except (requests.exceptions.RequestException, ValueError, KeyError, TypeError) as e:
        print(f"{e}")
        return (None, True) # this returns none for ID and true indicating an error 

def cycle_page(device):
    global page_index
    url = f"{server}/serve?id={fighter}&page={pages[page_index]}"
    
    if(display_url(device,url)):
        if page_index >= 2:
            page_index = 0
        else: page_index += 1
        return True
    else:
        return False




def main(device = None):

    global fighter
    global page_index
    global last_render

    if(device is None):
        device = create_device()

    while True:
        current, failed = check_cur()

        if failed:
            time.sleep(poll_time)
            continue
        elif current is None: # show the qr code
            url = f"{server}/qr"
            if fighter is not None:
                if(display_url(device,url)):
                    fighter = None

            time.sleep(poll_time)
            continue


        # if the current fighter is the same upon recheck            
        if current == fighter:
            # if its time for a render change
            if (time.monotonic() - last_render >= stat_time):
                if cycle_page(device):
                    last_render = time.monotonic()
            time.sleep(poll_time)
        # if the fighter is now different
        else:
            page_index = 0
            fighter = current
            if cycle_page(device):
                last_render = time.monotonic()
            else:
                last_render = time.monotonic() - stat_time
            time.sleep(poll_time)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass