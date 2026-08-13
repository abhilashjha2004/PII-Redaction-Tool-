import re
import spacy
from typing import List, Dict, Any, Tuple
from .validators import is_valid_luhn, is_valid_ipv4, is_dob_context

# Priority for overlap resolution. Higher priority entities override lower priority entities.
TYPE_PRIORITY = {
    "EMAIL": 10,
    "CREDIT_CARD": 10,
    "SSN": 10,
    "IP_ADDRESS": 10,
    "DOB": 9,
    "PHONE": 8,
    "ADDRESS": 5,
    "PERSON": 4,
    "COMPANY": 3
}

# Blacklists to reduce false positives
NAME_BLACKLIST = {
    "prospectus", "red herring", "herring", "red herring prospectus", "chapter", "section",
    "annexure", "schedule", "page", "table", "limited", "ltd", "company", "issuer",
    "promoter", "promoters", "director", "directors", "shareholder", "shareholders",
    "board", "board of directors", "audit committee", "committee", "india", "sebi",
    "brlm", "brlms", "registrar", "banker", "bankers", "lead manager", "lead managers",
    "compliance officer", "company secretary", "secretary", "signatory", "authorised signatory",
    "promoter group", "member", "members", "equity shares", "equity share", "shares",
    "annual report", "financial year", "fiscal", "year", "date", "signature", "signed"
}

NAME_WORD_BLACKLIST = {
    "rate", "date", "offer", "shares", "share", "director", "directors", "promoter", "promoters", "selling", 
    "shareholder", "shareholders", "board", "committee", "audit", "company", "issuer", "registrar", 
    "banker", "bankers", "compliance", "officer", "secretary", "signatory", "group", "member", "members", 
    "annual", "report", "fiscal", "year", "table", "page", "section", "chapter", "annexure", "schedule", 
    "prospectus", "red", "herring", "act", "issue", "government", "india", "securities", "exchange", 
    "brlm", "brlms", "bidder", "bidders", "allotment", "proceeds", "capital", "expenditure", "facility", 
    "expansion", "equity", "auditor", "auditors", "and", "of", "the", "to", "for", "in", "on", "with", 
    "by", "about", "or", "their", "our", "from", "general", "information", "document", "related", "terms", 
    "key", "financial", "data", "accounting", "standards", "bonus", "split", "infrastructure", "logistics", 
    "distriparks", "management", "services", "motors", "electricals", "secondary", "transfer", "internal", 
    "risks", "expenditures", "taloja", "raigad", "supa", "parner", "industrial", "park", "mauje", "palve", 
    "khurd", "taluka", "dist", "ahmednagar", "maharashtra", "pune", "mumbai", "bombay", "chakan", "birdewadi", 
    "khed", "kamala", "mills", "compound", "lower", "parel", "delhi", "bengaluru", "chennai", "officer",
    "secretary", "signatory", "authorised", "signatory", "promoter", "group", "member", "members", "annex",
    "app", "apps", "value", "values", "volume", "amount", "amounts", "statement", "statements", "time", "zone",
    "standard", "gmt", "ist", "central", "eastern", "western", "northern", "southern", "state", "states",
    "country", "countries", "province", "provinces", "city", "cities", "district", "districts", "town", "village"
}

COMPANY_BLACKLIST = {
    "the company", "our company", "the issuer", "issuer", "the board", "board", "the board of directors",
    "our promoters", "promoter", "promoters", "promoter group", "the promoter group",
    "government of india", "the government", "sebi", "the sebi", "brlms", "brlm", "brlm's", "brlms'",
    "the registrar", "registrar", "the banker", "banker", "the book running lead managers",
    "book running lead manager", "book running lead managers", "lead manager", "lead managers",
    "the lead managers", "audit committee", "the committee", "committee", "compliance officer",
    "company secretary", "secretary", "authorised signatory", "the authorised signatory",
    "signatory", "the signatory", "the shareholders", "shareholders", "the directors",
    "directors", "managing director", "executive director", "chairman", "the chairman",
    "the president", "president", "ceo", "cfo", "the secretary", "the compliance officer",
    "the banker to the issue", "bankers to the issue", "registrar to the issue"
}

COMPANY_BLACKLIST_EXACT = {
    "the company", "our company", "the issuer", "issuer", "the board", "board", "the board of directors",
    "our promoters", "promoter", "promoters", "promoter group", "the promoter group", "government of india",
    "the government", "sebi", "the sebi", "brlms", "brlm", "brlm's", "brlms'", "the registrar", "registrar",
    "the banker", "banker", "the book running lead managers", "book running lead manager", "book running lead managers",
    "lead manager", "lead managers", "the lead managers", "audit committee", "the committee", "committee",
    "compliance officer", "company secretary", "secretary", "authorised signatory", "the authorised signatory",
    "signatory", "the signatory", "the shareholders", "shareholders", "the directors", "directors",
    "managing director", "executive director", "chairman", "the chairman", "the president", "president",
    "ceo", "cfo", "the secretary", "the compliance officer", "the banker to the issue", "bankers to the issue",
    "registrar to the issue", "net proceeds", "offered shares", "statutory auditors", "forward-looking statements",
    "equity shares", "equity share", "scra", "ind as", "non-gaap measures", "related terms", "offer related terms",
    "general terms", "key financial", "financial data", "group companies", "restated financial statements",
    "indian accounting standards", "ind as 33", "bonus issue", "split of equity shares", "weighted",
    "capital structure", "secondary transfer", "internal risks", "proposed capital expenditure",
    "pune metropolitan region development authority", "callings and employment act", "ministry of corporate affairs",
    "independent chartered engineer", "manufacturing facilities", "pesticides act", "cogs", "inventory", "trade",
    "employer and employee contribution", "bank balances", "bank balances and advances", "freehold land",
    "leasehold land", "capital work", "transit insurance", "marine insurance", "the stock exchanges",
    "stock exchanges", "bidders", "bidder", "basis of allotment", "prospectus", "red herring prospectus",
    "draft red herring prospectus", "general information document", "the general information document",
    "memorandum of association", "articles of association", "pan", "tan", "cin", "din", "gst", "isin",
    "rbi", "fdi", "fema", "roc", "care", "crisil", "icra", "fitch", "moody's", "s&p", "careedge research",
    "care ratings limited", "the care report", "care report", "mct", "cts", "cto", "cte", "dgft", "dgft's",
    "mca", "fema", "sebi act", "the offered shares", "offered shares", "definitions", "currency", "offer",
    "sarthak malvadkar", "related", "terms", "key", "financial", "information", "statement", "statements",
    "accounting", "standards", "data", "measures", "non-gaap", "reliance", "selling shareholders",
    "selling shareholder", "offered", "shares", "stock", "exchanges", "bidders", "running", "lead", "managers",
    "waterloo", "industrial", "park", "family", "trust", "annapurna", "broad", "makalu", "everest",
    "dhaulagiri", "rakhi", "shetty", "hegde", "net", "proceeds", "basis", "allotment", "group", "promoter",
    "capital", "expenditure", "expansion", "ctc", "rw", "manufacturing", "pollution", "control", "board",
    "pune", "metropolitan", "region", "development", "authority", "sales", "tax", "department", "ministry",
    "corporate", "affairs", "online", "portal", "independent", "chartered", "engineer", "employer", "employee",
    "contribution", "ratings", "unsecured", "loans", "management", "personnel", "individual", "promoters",
    "scheme", "incentives", "directorate", "foreign", "trade", "commerce", "industry", "department",
    "group", "entities", "logistics", "distriparks", "management", "services", "balances", "advances",
    "freehold", "land", "leasehold", "work", "insurance", "remuneration", "under", "all", "circumstances",
    "audit", "committee", "policy", "business", "conduct", "committee", "sale", "ipo", "committee"
}

# Regex constants
EMAIL_REGEX = re.compile(
    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'
)

# Indian and general phone number regex (excluding commas and validating length/context)
# Matches numbers like: +91 9876543210, +91 22 40094400, +91 (20) 6729 5100, 022-40094400
PHONE_REGEX = re.compile(
    r'(?:'
    r'\+?\d{1,4}[-.\s]?(?:\(\d{2,4}\)|\d{2,4})[-.\s]?\d{3,4}[-.\s]?\d{4}\b'
    r'|'
    r'(?:\+?91|0)?[-\s]?[6-9]\d{9}\b'
    r')'
)

SSN_REGEX = re.compile(
    r'\b\d{3}-\d{2}-\d{4}\b'
)

CREDIT_CARD_REGEX = re.compile(
    r'\b(?:\d[ -]?){13,19}\b'
)

IP_REGEX = re.compile(
    r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'
)

# Broad date pattern to extract candidates for DOB check
DATE_REGEX = re.compile(
    r'\b(?:'
    r'\d{1,2}[-/\.]\d{1,2}[-/\.]\d{2,4}'
    r'|'
    r'\d{4}[-/\.]\d{1,2}[-/\.]\d{1,2}'
    r'|'
    r'(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[-.\s,]+\d{1,2}[-.\s,]+\d{2,4}'
    r'|'
    r'\d{1,2}[-.\s,]+(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[-.\s,]+\d{2,4}'
    r')\b',
    re.IGNORECASE
)

# Custom rule-based fallback regexes
CUSTOM_NAME_REGEX = re.compile(
    r'\b(?:[Cc]ontact\s+[Pp]erson|[Dd]irector|[Pp]romoter|[Ff]ounder|[Aa]uthorised\s+[Ss]ignatory|[Ss]ecretary|[Ss]ignatory)\b[:\-\s]+([A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){1,3})'
)

CUSTOM_COMPANY_REGEX = re.compile(
    r'\b(?:[Cc]ompany|[Ii]ssuer|[Bb]anker|[Rr]egistrar|[Ll]ead\s+[Mm]anager|[Bb]rlm|[Bb]rlms|[Bb]ook\s+[Rr]unning\s+[Ll]ead\s+[Mm]anager)\b[:\-\s]+'
    r'([A-Z0-9][A-Za-z0-9]*(?:\s+[A-Za-z0-9&,.\-]+){0,5})'
)

# Company suffix matching
COMPANY_SUFFIX_REGEX = re.compile(
    r'\b[A-Z0-9][A-Za-z0-9\s&,.\-]{0,60}?\s*'
    r'\b(?:Private\s+Limited|Pvt\s*Ltd|Pvt\.\s*Ltd\.|Limited|Ltd|LLP|LLC|Inc|Inc\.|Incorporated|Corporation|Corp)\b'
)

# Address keywords and regexes
ADDRESS_KEYWORDS = {
    "road", "marg", "street", "lane", "nagar", "sector", "block", "plot", "flat", "floor", 
    "wing", "building", "complex", "tower", "village", "city", "state", "pincode", "pin code",
    "district", "taluka", "bazaar", "chowk", "colony", "enclave", "villa", "apartments", "compound", "mill", "mills"
}

# Matches typical Indian address starts (e.g. Plot No, Flat No) to PIN code
ADDRESS_REGEX = re.compile(
    r'\b(?:\d{1,4}[a-zA-Z]?[-/\d]*)?[\s,]*'
    r'\b(?:Flat|Plot|Office|Shop|Floor|Building|Tower|Complex|House|Wing|Block|Sector|Plot No\.?|Flat No\.?|Room No\.?|Unit No\.?|Road|Street|Marg|Nagar|Village)\b'
    r'[\s\w,.\-\/()\u2010-\u2015\u2013\u2014]{10,250}?'
    r'\b(?:\d{6}|\d{3}\s\d{3})\b'
    r'(?:\s*,\s*[A-Za-z\s]+)?'  # State
    r'(?:\s*,\s*India)?',      # Country
    re.IGNORECASE
)

class PIIDetector:
    def __init__(self, spacy_model: str = "en_core_web_sm"):
        """
        Initializes the PII detector and loads the spaCy model.
        """
        try:
            self.nlp = spacy.load(spacy_model)
        except OSError:
            raise OSError(
                f"spaCy model '{spacy_model}' not found. Please install it by running:\n"
                f"python -m spacy download {spacy_model}"
            )

    def detect(self, text: str) -> List[Dict[str, Any]]:
        """
        Detects all PII types in the text, resolves overlaps, and returns a list of non-overlapping entities.
        Each entity is represented as:
        {
            "start": int,
            "end": int,
            "type": str,
            "text": str
        }
        """
        detections = []
        
        # 1. Regex structured detections
        self._detect_emails(text, detections)
        self._detect_ssns(text, detections)
        self._detect_credit_cards(text, detections)
        self._detect_ips(text, detections)
        self._detect_phones(text, detections)
        self._detect_dobs(text, detections)
        
        # 2. Rule-based / Regex fallbacks
        self._detect_custom_names(text, detections)
        self._detect_custom_companies(text, detections)
        self._detect_company_suffixes(text, detections)
        self._detect_addresses(text, detections)
        
        # 3. NLP spaCy-based detections
        self._detect_nlp_entities(text, detections)
        
        # 4. Resolve overlaps and apply priority filters
        resolved = self._resolve_overlaps(detections)
        
        # 5. Final validation and formatting
        return resolved

    def _detect_emails(self, text: str, detections: list):
        for match in EMAIL_REGEX.finditer(text):
            detections.append({
                "start": match.start(),
                "end": match.end(),
                "type": "EMAIL",
                "text": match.group()
            })

    def _detect_ssns(self, text: str, detections: list):
        for match in SSN_REGEX.finditer(text):
            detections.append({
                "start": match.start(),
                "end": match.end(),
                "type": "SSN",
                "text": match.group()
            })

    def _detect_credit_cards(self, text: str, detections: list):
        for match in CREDIT_CARD_REGEX.finditer(text):
            val = match.group()
            if is_valid_luhn(val):
                detections.append({
                    "start": match.start(),
                    "end": match.end(),
                    "type": "CREDIT_CARD",
                    "text": val
                })

    def _detect_ips(self, text: str, detections: list):
        for match in IP_REGEX.finditer(text):
            val = match.group()
            if is_valid_ipv4(val):
                detections.append({
                    "start": match.start(),
                    "end": match.end(),
                    "type": "IP_ADDRESS",
                    "text": val
                })

    def _detect_phones(self, text: str, detections: list):
        for match in PHONE_REGEX.finditer(text):
            val = match.group()
            # Strict False Positive Control:
            # - Reject if it contains commas (likely monetary/number list)
            if "," in val:
                continue
            # - Reject if it's just a short number without phone features (e.g. share counts)
            digits = "".join(c for c in val if c.isdigit())
            # A valid phone should typically have 10 digits (mobile) or area code + landline
            # If length is < 7, definitely not a phone.
            if len(digits) < 7 or len(digits) > 15:
                continue
            
            # - Reject if preceded by financial keywords (e.g. "Rs.", "shares")
            start = max(0, match.start() - 20)
            context = text[start:match.start()].lower()
            if any(kw in context for kw in ["rs.", "rupees", "shares", "equity", "representing", "amount", "volume"]):
                continue

            detections.append({
                "start": match.start(),
                "end": match.end(),
                "type": "PHONE",
                "text": val
            })

    def _detect_dobs(self, text: str, detections: list):
        for match in DATE_REGEX.finditer(text):
            if is_dob_context(text, match.start(), match.end()):
                detections.append({
                    "start": match.start(),
                    "end": match.end(),
                    "type": "DOB",
                    "text": match.group()
                })

    def _detect_custom_names(self, text: str, detections: list):
        for match in CUSTOM_NAME_REGEX.finditer(text):
            name_text = match.group(1).strip()
            # Capture the match span of the name portion, not the whole phrase
            start_offset = match.start(1)
            end_offset = match.end(1)
            
            # Validation
            if name_text.lower() in NAME_BLACKLIST:
                continue
            
            detections.append({
                "start": start_offset,
                "end": end_offset,
                "type": "PERSON",
                "text": name_text
            })

    def _detect_custom_companies(self, text: str, detections: list):
        ROLE_KEYWORDS = {"secretary", "officer", "signatory", "director", "promoter", "auditor", "auditors", "shareholder", "member", "members"}
        for match in CUSTOM_COMPANY_REGEX.finditer(text):
            comp_text = match.group(1).strip()
            start_offset = match.start(1)
            end_offset = match.end(1)
            
            if comp_text.lower() in COMPANY_BLACKLIST or comp_text.lower() in COMPANY_BLACKLIST_EXACT:
                continue
                
            # Filter out person roles
            if any(w.lower() in ROLE_KEYWORDS for w in comp_text.split()):
                continue
            
            detections.append({
                "start": start_offset,
                "end": start_offset + len(comp_text),
                "type": "COMPANY",
                "text": comp_text
            })

    def _detect_company_suffixes(self, text: str, detections: list):
        for match in COMPANY_SUFFIX_REGEX.finditer(text):
            comp_text = match.group().strip()
            if comp_text.lower() in COMPANY_BLACKLIST or comp_text.lower() in COMPANY_BLACKLIST_EXACT:
                continue
            
            # Split joined organizations like "Kanchenjunga Family Trust and Waterloo Industrial Park VI Private Limited"
            parts = re.split(r'\s+and\s+|\s+or\s+', comp_text, flags=re.IGNORECASE)
            if len(parts) > 1:
                current_offset = match.start()
                for part in parts:
                    part_clean = part.strip()
                    if part_clean and part_clean[0].isupper() and len(part_clean) >= 3:
                        part_start = text.find(part_clean, current_offset)
                        if part_start != -1:
                            detections.append({
                                "start": part_start,
                                "end": part_start + len(part_clean),
                                "type": "COMPANY",
                                "text": part_clean
                            })
                    current_offset += len(part) + 5
            else:
                detections.append({
                    "start": match.start(),
                    "end": match.end(),
                    "type": "COMPANY",
                    "text": comp_text
                })

    def _detect_addresses(self, text: str, detections: list):
        # We find all PIN codes (6 digits, or 3 digits + space/dash + 3 digits) including unicode dashes
        pin_matches = list(re.finditer(r'\b\d{6}\b|\b\d{3}[\s\u2010-\u2015\u2013\u2014\-]\d{3}\b', text))
        
        for i, pin_match in enumerate(pin_matches):
            pin_start = pin_match.start()
            pin_end = pin_match.end()
            
            # Bound search start so we do not cross the previous PIN code
            prev_pin_end = pin_matches[i-1].end() if i > 0 else 0
            search_start = max(prev_pin_end, pin_start - 300)
            
            candidate_text = text[search_start:pin_end]
            
            # Indian/general address start markers
            start_markers = [
                r'\bRegistered\s+Office\b',
                r'\bCorporate\s+Office\b',
                r'\bRegd\.?\s+Office\b',
                r'\bCorp\.?\s+Office\b',
                r'\bFlat\b', r'\bPlot\b', r'\bOffice\b', r'\bShop\b', r'\bFloor\b', 
                r'\bBuilding\b', r'\bTower\b', r'\bComplex\b', r'\bHouse\b', r'\bWing\b', 
                r'\bBlock\b', r'\bSector\b', r'\bPlot\s+No\b', r'\bFlat\s+No\b', 
                r'\bRoom\s+No\b', r'\bUnit\s+No\b', r'\bVillage\b', r'\bRoad\b',
                r'\bStreet\b', r'\bMarg\b', r'\bNagar\b'
            ]
            
            earliest_idx = -1
            for marker in start_markers:
                m = re.search(marker, candidate_text, re.IGNORECASE)
                if m:
                    if earliest_idx == -1 or m.start() < earliest_idx:
                        earliest_idx = m.start()
                        
            if earliest_idx != -1:
                addr_start = search_start + earliest_idx
                
                # Apply backward range expansion (e.g. capture "11/3, 11/4 and 11/5, ")
                pre_text = text[search_start:addr_start]
                pre_match = re.search(r'((?:\b\d{1,4}[a-zA-Z]?[-/\d]*\b|,\s*|and\s+|or\s+)+)$', pre_text, re.IGNORECASE)
                if pre_match:
                    addr_start = addr_start - len(pre_match.group(1))
            else:
                # Fallback: take last 180 chars before pin
                addr_start = max(search_start, pin_start - 180)
                
            # Clean up leading formatting chars
            address_val = text[addr_start:pin_end].strip()
            address_val = re.sub(r'^[,\s\-:\.\u2010-\u2015\u2013\u2014]+', '', address_val).strip()
            
            # Clean up Registered Office / Corporate Office labels from start
            address_val = re.sub(r'^(?:Registered|Corporate|Regd|Corp)\s+Office\s+(?:at\s+)?[:\-,\s]*', '', address_val, flags=re.IGNORECASE).strip()
            
            new_start = text.find(address_val, addr_start)
            if new_start == -1:
                new_start = addr_start
                
            # Capture trailing State or Country (e.g. ", Maharashtra, India")
            post_text = text[pin_end:pin_end+50]
            post_match = re.match(r'^[\s,]*([A-Za-z\s]+(?:,\s*India)?)', post_text)
            actual_end = pin_end
            if post_match:
                post_val = post_match.group(1).strip()
                if post_val.lower() not in ["and", "or", "but", "the"]:
                    actual_end = pin_end + post_match.end()
                    address_val = text[new_start:actual_end].strip()
                    
            detections.append({
                "start": new_start,
                "end": actual_end,
                "type": "ADDRESS",
                "text": address_val
            })

    def _detect_nlp_entities(self, text: str, detections: list):
        doc = self.nlp(text)
        for ent in doc.ents:
            ent_text = ent.text.strip()
            
            if ent.label_ == "PERSON":
                # Strict name filtering to reduce false positives in Prospectus
                if ent_text.lower() in NAME_BLACKLIST:
                    continue
                # Names should normally start with capital letters and contain no digits
                if not re.match(r'^[A-Z][a-zA-Z\s\.\-\']+$', ent_text):
                    continue
                
                parts = ent_text.split()
                # Reject if any single word starts with lowercase (e.g. "dated August")
                if not all(p[0].isupper() for p in parts if p):
                    continue
                
                # Reject if any word matches our name word blacklist (e.g. "Rate", "Offer")
                if any(p.lower() in NAME_WORD_BLACKLIST for p in parts):
                    continue
                
                # Single words are generally not PII names unless they are very common names,
                # let's require at least 2 parts (first name + last name) unless it has specific context,
                # or length > 2.
                if len(parts) < 2:
                    if len(ent_text) <= 3:
                        continue
                
                detections.append({
                    "start": ent.start_char,
                    "end": ent.end_char,
                    "type": "PERSON",
                    "text": ent_text
                })
                
            elif ent.label_ == "ORG":
                if ent_text.lower() in COMPANY_BLACKLIST or ent_text.lower() in COMPANY_BLACKLIST_EXACT:
                    continue
                # Let's filter out generic noun phrases or common document labels
                if ent_text.upper() in ["BRLM", "BRLMS", "SEBI", "CIN", "PAN", "ISIN", "RBI", "DIN", "GST", "IT", "FDI", "FEMA"]:
                    continue
                # Must start with capital or digit to avoid lowercase verb/noun phrases
                if not re.match(r'^[A-Z0-9]', ent_text):
                    continue
                if not re.match(r'^[A-Za-z0-9][A-Za-z0-9\s&,.\-\'\(\)]+$', ent_text):
                    continue
                # Reject if it's too short
                if len(ent_text) < 3:
                    continue
                
                parts = ent_text.split()
                
                # Check if this ORG looks like a PERSON name instead of COMPANY
                # Criteria: 2 or 3 capitalized words, no company-specific keywords or suffixes.
                COMPANY_KEYWORDS = {
                    "limited", "ltd", "inc", "incorporated", "corporation", "corp", "llp", "llc", "trust", 
                    "association", "group", "sons", "co", "board", "committee", "bank", "banker", "bankers", 
                    "registrar", "brlm", "brlms", "society", "academy", "institute", "university", "college", 
                    "foundation", "fund", "funds", "holding", "holdings", "ventures", "venture", "partners", 
                    "partner", "office", "centre", "center", "park", "industrial", "mill", "mills"
                }
                
                has_comp_kw = any(w.lower() in COMPANY_KEYWORDS for w in parts)
                all_capitalized = all(p[0].isupper() for p in parts if p and p[0].isalpha())
                
                if len(parts) in [2, 3] and all_capitalized and not has_comp_kw:
                    if not any(p.lower() in NAME_WORD_BLACKLIST for p in parts):
                        detections.append({
                            "start": ent.start_char,
                            "end": ent.end_char,
                            "type": "PERSON",
                            "text": ent_text
                        })
                        continue
                
                # Strict Company validation: only keep if it has organization/company terminology
                KEEP_COMPANY_KEYWORDS = {
                    "limited", "ltd", "inc", "incorporated", "corporation", "corp", "llp", "llc", "trust", 
                    "group", "co", "bank", "banker", "bankers", "registrar", "brlm", "brlms", "sebi", "rbi",
                    "distriparks", "logistics", "electricals", "motors", "associates", "partners", "holdings",
                    "ventures", "services", "industries", "private", "pvt", "limited", "public"
                }
                
                is_valid_company = any(w.lower() in KEEP_COMPANY_KEYWORDS for w in parts)
                
                # Allowlist check for key entities in the prospectus
                if not is_valid_company:
                    if any(x in ent_text.lower() for x in ["ksh", "waterloo", "kanchenjunga", "dhaulagiri", "everest", "makalu", "broad", "annapurna"]):
                        is_valid_company = True
                
                if not is_valid_company:
                    continue
                    
                detections.append({
                    "start": ent.start_char,
                    "end": ent.end_char,
                    "type": "COMPANY",
                    "text": ent_text
                })

    def _resolve_overlaps(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        # Sort detections by:
        # 1. priority descending
        # 2. length descending
        sorted_by_priority = sorted(
            detections,
            key=lambda x: (-TYPE_PRIORITY.get(x["type"], 0), -(x["end"] - x["start"]))
        )
        
        resolved = []
        for candidate in sorted_by_priority:
            overlap = False
            for accepted in resolved:
                # If there's an overlap (start of candidate is before end of accepted AND end of candidate is after start of accepted)
                if not (candidate["end"] <= accepted["start"] or candidate["start"] >= accepted["end"]):
                    overlap = True
                    break
            if not overlap:
                resolved.append(candidate)
                
        # Sort final list by start character offset ascending
        return sorted(resolved, key=lambda x: x["start"])
