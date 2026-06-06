import random
import re
import datetime

# Mod10 Algorithm
def mod10_checksum(card_number: str) -> int:
    def digits_of(n):
        return [int(d) for d in str(n)]
    digits = digits_of(card_number)
    odd_digits = digits[-1::-2]
    even_digits = digits[-2::-2]
    checksum = sum(odd_digits)
    for d in even_digits:
        checksum += sum(digits_of(d * 2))
    return checksum % 10

def mod10_validate(card_number: str) -> bool:
    card_number = re.sub(r'\D', '', card_number)
    if len(card_number) < 2:
        return False
    return mod10_checksum(card_number[:-1]) == int(card_number[-1])

def generate_full_card_number(bin_prefix: str, length: int = 16) -> str:
    remaining = length - len(bin_prefix) - 1
    if remaining < 0:
        return bin_prefix[:length]
    random_part = ''.join(str(random.randint(0,9)) for _ in range(remaining))
    partial = bin_prefix + random_part
    check_digit = (10 - mod10_checksum(partial + '0')) % 10
    return partial + str(check_digit)

def random_expiry() -> str:
    now = datetime.datetime.now()
    year_offset = random.randint(1, 3)
    month = random.randint(1, 12)
    exp_year = now.year + year_offset
    if exp_year == now.year and month < now.month:
        month = now.month
        if month > 12:
            month = 12
            exp_year += 1
    return f"{month:02d}/{exp_year % 100:02d}"

def random_cvv() -> str:
    return f"{random.randint(0, 999):03d}"

BRAND_BINS = {
    "Visa": ["4"],
    "Mastercard": ["51","52","53","54","55","2221","2222","2223","2224","2225","2226","2227","2228","2229","223","224","225","226","227","228","229","23","24","25","26","27"],
    "Amex": ["34","37"],
    "Discover": ["6011","65","644","645","646","647","648","649"],
    "RuPay": ["60","6521","508","353"]
}

def generate_bin(brand: str) -> str:
    prefixes = BRAND_BINS[brand]
    chosen = random.choice(prefixes)
    target_len = 8 if brand == "Amex" else 6
    if brand == "Discover" and len(chosen) >= 6:
        target_len = 8
    bin_num = chosen
    while len(bin_num) < target_len:
        bin_num += str(random.randint(0,9))
    return bin_num[:target_len]

def generate_test_card(brand: str = None) -> dict:
    if not brand:
        brand = random.choice(list(BRAND_BINS.keys()))
    bin_prefix = generate_bin(brand)
    card_len = 15 if brand == "Amex" else 16
    card_num = generate_full_card_number(bin_prefix, card_len)
    return {
        "number": card_num,
        "expiry": random_expiry(),
        "cvv": random_cvv(),
        "brand": brand
    }

def generate_card_from_bin(bin_prefix: str) -> dict:
    bin_prefix = re.sub(r'\D', '', bin_prefix)
    if len(bin_prefix) < 6:
        raise ValueError("BIN must be at least 6 digits")
    first = bin_prefix[0]
    if first == '4':
        brand = "Visa"
        length = 16
    elif first == '5' or (len(bin_prefix)>=2 and bin_prefix[:2] in ['22','23','24','25','26','27']):
        brand = "Mastercard"
        length = 16
    elif len(bin_prefix)>=2 and bin_prefix[:2] in ['34','37']:
        brand = "Amex"
        length = 15
    elif len(bin_prefix)>=4 and bin_prefix[:4]=='6011' or bin_prefix[0]=='6':
        brand = "Discover"
        length = 16
    else:
        brand = "Unknown"
        length = 16
    card_num = generate_full_card_number(bin_prefix[:min(len(bin_prefix), length-1)], length)
    return {
        "number": card_num,
        "expiry": random_expiry(),
        "cvv": random_cvv(),
        "brand": brand,
        "bin": bin_prefix[:8]
    }

def format_card_number(card_number: str) -> str:
    card_number = re.sub(r'\D', '', card_number)
    if len(card_number) == 15:
        return f"{card_number[:4]} {card_number[4:10]} {card_number[10:]}"
    elif len(card_number) == 16:
        return f"{card_number[:4]} {card_number[4:8]} {card_number[8:12]} {card_number[12:]}"
    else:
        return card_number