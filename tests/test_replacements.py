import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.replacement_generator import PIIReplacer

def test_replacements_consistency():
    replacer = PIIReplacer(seed=42)
    
    # 1. Consistent names
    name1 = replacer.get_replacement("PERSON", "Rashi Patil")
    name2 = replacer.get_replacement("PERSON", "Rashi Patil")
    assert name1 == name2
    
    # 2. Consistent emails
    email1 = replacer.get_replacement("EMAIL", "rashi.patil@gmail.com")
    email2 = replacer.get_replacement("EMAIL", "rashi.patil@gmail.com")
    assert email1 == email2

def test_seed_reproducibility():
    replacer_a = PIIReplacer(seed=123)
    replacer_b = PIIReplacer(seed=123)
    
    name_a = replacer_a.get_replacement("PERSON", "Rashi Patil")
    name_b = replacer_b.get_replacement("PERSON", "Rashi Patil")
    assert name_a == name_b

def test_relationship_preservation():
    # When PERSON is requested first
    replacer = PIIReplacer(seed=100)
    fake_name = replacer.get_replacement("PERSON", "Rashi Patil")
    
    # Check that parts of the fake name are in the generated email
    fake_email = replacer.get_replacement("EMAIL", "rashi.patil@gmail.com")
    
    # Extract name parts from fake name
    name_parts = [p.lower() for p in fake_name.split()]
    email_local = fake_email.split("@")[0].lower()
    
    # The email local part should contain at least one part of the fake name (e.g. john or doe)
    assert any(part in email_local for part in name_parts if len(part) > 2)
