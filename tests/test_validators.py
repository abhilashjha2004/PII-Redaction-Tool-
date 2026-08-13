import sys
import os
# Add src to the path so we can import modules
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.validators import is_valid_luhn, is_valid_ipv4, is_dob_context

def test_luhn_validation():
    # Valid Visa card numbers (mock numbers that pass Luhn check)
    assert is_valid_luhn("4111111111111111") == True
    assert is_valid_luhn("4388576018402621") == True
    
    # Invalid card numbers
    assert is_valid_luhn("49927398717") == False
    assert is_valid_luhn("1234567890123") == False
    assert is_valid_luhn("abc") == False

def test_ipv4_validation():
    # Valid IPs
    assert is_valid_ipv4("192.168.1.1") == True
    assert is_valid_ipv4("0.0.0.0") == True
    assert is_valid_ipv4("255.255.255.255") == True
    
    # Invalid IPs
    assert is_valid_ipv4("256.0.0.1") == False
    assert is_valid_ipv4("192.168.1") == False
    assert is_valid_ipv4("192.168.1.256") == False
    assert is_valid_ipv4("192.168.01.1") == False # Leading zero in multi-digit is rejected
    assert is_valid_ipv4("192.168.a.1") == False

def test_dob_context_validation():
    text_with_context = "His Date of Birth is 12/05/1998, which is in the past."
    # The date is at index 21 to 31
    assert is_dob_context(text_with_context, 21, 31, context_window_before=40) == True
    
    text_no_context = "We expect the report to be ready by 12/05/1998."
    assert is_dob_context(text_no_context, 36, 46, context_window_before=40) == False
    
    text_short_context = "DOB: 12/05/1998"
    assert is_dob_context(text_short_context, 5, 15, context_window_before=10) == True
