import re

def is_valid_luhn(card_number: str) -> bool:
    """
    Validates a credit card number using the Luhn algorithm.
    """
    clean_number = "".join(c for c in card_number if c.isdigit())
    if not clean_number or len(clean_number) < 13 or len(clean_number) > 19:
        return False
    
    digits = [int(d) for d in clean_number]
    checksum = 0
    # Double every second digit starting from the right (1-indexed)
    for i, digit in enumerate(reversed(digits)):
        if i % 2 == 1:
            doubled = digit * 2
            if doubled > 9:
                doubled -= 9
            checksum += doubled
        else:
            checksum += digit
            
    return checksum % 10 == 0

def is_valid_ipv4(ip: str) -> bool:
    """
    Validates an IPv4 address to ensure each octet is between 0 and 255.
    """
    parts = ip.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not part.isdigit():
            return False
        # Do not allow leading zeros in multi-digit octets (e.g. 01 or 001) to prevent ambiguity,
        # but single "0" is allowed.
        if len(part) > 1 and part[0] == '0':
            return False
        val = int(part)
        if val < 0 or val > 255:
            return False
    return True

def is_dob_context(text: str, match_start: int, match_end: int, context_window_before: int = 40, context_window_after: int = 10) -> bool:
    """
    Checks if a matching date pattern is actually a Date of Birth
    by searching for keywords like DOB, born, birth, etc., in its immediate context.
    """
    # Extract context window before and after
    start = max(0, match_start - context_window_before)
    end = min(len(text), match_end + context_window_after)
    
    context_before = text[start:match_start].lower()
    context_after = text[match_end:end].lower()
    
    # We want to match whole words or parts of words indicating birth
    dob_keywords = [
        r"\bdob\b",
        r"\bd\.o\.b\b",
        r"\bborn\b",
        r"\bbirth\b",
        r"\bdate of birth\b",
        r"\bbirthdate\b"
    ]
    
    # Compile regex pattern to match keywords
    pattern = re.compile("|".join(dob_keywords))
    
    return bool(pattern.search(context_before) or pattern.search(context_after))
