from datetime import datetime
import re

def normalize_text(name):
    name = name.lower().strip()
    name_arr = name.split('')
    name = " ".join(name_arr)

    return name

def normalize_weight(weight):
    if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
        return "N/A"

    if weight <= 115:
        return "Strawweight"
    elif weight <= 125:
        return "Flyweight"
    elif weight <= 135:
        return "Bantamweight"
    elif weight <= 145:
        return "Featherweight"
    elif weight <= 155:
        return "Lightweight"
    elif weight <= 170:
        return "Welterweight"
    elif weight <= 185:
        return "Middleweight"
    elif weight <= 205:
        return "Light heavyweight"
    else:
        return "Heavyweight"

def normalize_age(date):
    if date == 0 or date is None or date == "":
        return "N/A"

    try:
        birth_date = datetime.fromisoformat(date).date()
    except (ValueError, TypeError):
        return "N/A"
    today = datetime.today().date()

    age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))

    return age

def normalize_height(height):
    if height == 0 or height == None or height == "":
        return "N/A"

    feet = height // 12
    inches = height % 12

    return f"{feet}'  {inches}\" "

FIGHTER_ID_RE = re.compile(r"^[0-9a-f]{16}$")
def validate_hex(fighter_id):
    # regex validates if its a 16 long hex number 
    # return true if the id is a string and it matches the formatting of the hex
    return isinstance(fighter_id, str) and bool(FIGHTER_ID_RE.fullmatch(fighter_id))