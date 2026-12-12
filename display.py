import requests, time, io, os
from PIL import Image

server = os.environ.get("PUNCHCARD_SERVER_URL", "http://127.0.0.1:5000").rstrip("/")

# use single session rather than opening and closing a new one with get every time
session = requests.Session()
session.headers.update({"Accept": "application/json"})

poll_time = 5
stat_time = 30

fighter = 0;page_index = 0;last_render = 0
pages = ["physical", "striking", "grappling"]


def create_device():
    from luma.core.interface.serial import spi
    from luma.lcd.device import ili9341

    serial = spi(port=0, device=0, gpio_DC=24, gpio_RST=25)
    return ili9341(serial, rotate=1)
        

def check_cur():

    try:
        r = session.get(f"{server}/current", timeout=(5, 10))
        r.raise_for_status()
        data = r.json()
        return data["active_fighter_id"]
    except (requests.exceptions.RequestException, ValueError, KeyError) as e:
        print(f"{e}")
        return None



def cycle_page(device):
    global page_index

    try:
        r = session.get(f"{server}/serve?id={fighter}&page={pages[page_index]}", timeout=(5, 25))
        r.raise_for_status()
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        device.display(img)

        if page_index >= 2:
            page_index = 0
        else: page_index += 1

        return True

    except (requests.exceptions.RequestException, Image.UnidentifiedImageError, OSError) as e:
        print(f"{e}")
        return False


def main(device = None):

    global fighter
    global page_index
    global last_render

    if(device is None):
        device = create_device()

    while True:
        current = check_cur()
        if current is None:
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