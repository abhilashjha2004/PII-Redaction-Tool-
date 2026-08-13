import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import pytest
from src.pii_detector import PIIDetector

@pytest.fixture(scope="module")
def detector():
    # Load detector with the small English model
    return PIIDetector(spacy_model="en_core_web_sm")

def test_detect_emails(detector):
    text = "Please reach out to developer.test@example.com or support@company.org."
    results = detector.detect(text)
    
    emails = [r["text"] for r in results if r["type"] == "EMAIL"]
    assert "developer.test@example.com" in emails
    assert "support@company.org" in emails
    assert len(emails) == 2

def test_detect_phones(detector):
    text = "Call us at +91 9876543210 or +91 22 40094400 or +91 (20) 6729 5100."
    results = detector.detect(text)
    
    phones = [r["text"] for r in results if r["type"] == "PHONE"]
    assert "+91 9876543210" in phones
    assert "+91 22 40094400" in phones
    assert "+91 (20) 6729 5100" in phones

def test_phone_false_positives(detector):
    # Ordinary financial numbers or quantities should not be classified as phone numbers
    text = "The company raised 12,34,56,789 equity shares valued at Rs. 100,000,000."
    results = detector.detect(text)
    
    phones = [r["text"] for r in results if r["type"] == "PHONE"]
    assert len(phones) == 0

def test_detect_ssns(detector):
    text = "My SSN is 123-45-6789."
    results = detector.detect(text)
    
    ssns = [r["text"] for r in results if r["type"] == "SSN"]
    assert "123-45-6789" in ssns

def test_detect_ips(detector):
    text = "The server is hosted at 192.168.1.50 and gateway is 10.0.0.1."
    results = detector.detect(text)
    
    ips = [r["text"] for r in results if r["type"] == "IP_ADDRESS"]
    assert "192.168.1.50" in ips
    assert "10.0.0.1" in ips

def test_detect_dobs(detector):
    text = "Her DOB is 12/05/1998, but the general date of the meeting is October 24, 2026."
    results = detector.detect(text)
    
    dobs = [r["text"] for r in results if r["type"] == "DOB"]
    assert "12/05/1998" in dobs
    assert "October 24, 2026" not in dobs

def test_detect_names_and_companies(detector):
    text = "The Director of the firm is Rajesh Kumar. The Issuer company is Scalar AI Private Limited."
    results = detector.detect(text)
    
    # Extract PERSON and COMPANY
    names = [r["text"] for r in results if r["type"] == "PERSON"]
    companies = [r["text"] for r in results if r["type"] == "COMPANY"]
    
    assert any("Rajesh Kumar" in name for name in names)
    assert any("Scalar AI Private Limited" in comp for comp in companies)

def test_detect_addresses(detector):
    text = "The corporate office is situated at Plot No. 12, Kamala Mills Compound, Senapati Bapat Marg, Mumbai 400013, Maharashtra, India."
    results = detector.detect(text)
    
    addresses = [r["text"] for r in results if r["type"] == "ADDRESS"]
    assert len(addresses) > 0
    assert "400013" in addresses[0]
