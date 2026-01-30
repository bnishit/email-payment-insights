"""
Extraction utilities for amounts, merchants, and dates from emails.
"""

import re
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from typing import Optional, Tuple


class HTMLTextExtractor(HTMLParser):
    """Extract plain text from HTML, handling common email formats."""

    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_tags = {'script', 'style', 'head'}
        self.current_skip = False

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.skip_tags:
            self.current_skip = True

    def handle_endtag(self, tag):
        if tag.lower() in self.skip_tags:
            self.current_skip = False

    def handle_data(self, data):
        if not self.current_skip:
            self.text_parts.append(data)

    def get_text(self):
        return ' '.join(self.text_parts)


def html_to_text(html_content: str) -> str:
    """Convert HTML to plain text."""
    parser = HTMLTextExtractor()
    try:
        parser.feed(html_content)
        return parser.get_text()
    except Exception:
        # Fallback: strip tags with regex
        text = re.sub(r'<[^>]+>', ' ', html_content)
        return re.sub(r'\s+', ' ', text).strip()


def extract_amount(text: str, patterns: list) -> Optional[float]:
    """
    Extract monetary amount from text using provided patterns.

    Args:
        text: Text to search for amount
        patterns: List of regex patterns with capture group for amount

    Returns:
        Float amount or None if not found
    """
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            amount_str = match.group(1)
            # Remove commas and convert to float
            amount_str = amount_str.replace(',', '')
            try:
                return float(amount_str)
            except ValueError:
                continue
    return None


def extract_amount_from_sources(
    subject: str,
    body: str,
    html: str,
    rule: dict
) -> Optional[float]:
    """
    Extract amount based on rule configuration.

    Args:
        subject: Email subject
        body: Plain text body
        html: HTML body
        rule: Rule dict with amount_patterns and amount_source

    Returns:
        Float amount or None
    """
    patterns = rule.get('amount_patterns', [])
    source = rule.get('amount_source', 'subject')

    # Try primary source first
    if source == 'subject':
        amount = extract_amount(subject, patterns)
        if amount:
            return amount
        # Fallback to body
        amount = extract_amount(body, patterns)
        if amount:
            return amount
        # Fallback to HTML
        if html:
            return extract_amount(html_to_text(html), patterns)

    elif source == 'body':
        amount = extract_amount(body, patterns)
        if amount:
            return amount
        # Fallback to subject
        amount = extract_amount(subject, patterns)
        if amount:
            return amount

    elif source == 'html':
        if html:
            amount = extract_amount(html_to_text(html), patterns)
            if amount:
                return amount
        # Fallback to body
        amount = extract_amount(body, patterns)
        if amount:
            return amount
        # Fallback to subject
        return extract_amount(subject, patterns)

    return None


def extract_merchant(
    subject: str,
    body: str,
    from_addr: str,
    rule: dict
) -> str:
    """
    Extract merchant/payee name based on rule configuration.

    Args:
        subject: Email subject
        body: Email body text
        from_addr: Sender email address
        rule: Rule dict with merchant_from and merchant_patterns

    Returns:
        Merchant name string
    """
    merchant_from = rule.get('merchant_from', 'subject')
    patterns = rule.get('merchant_patterns', [])

    # Fixed merchant value
    if merchant_from == 'fixed':
        return rule.get('merchant_value', 'Unknown')

    # Extract from sender email domain
    if merchant_from == 'sender':
        return extract_domain_name(from_addr)

    # Extract from subject
    if merchant_from == 'subject':
        text = subject
    else:  # body
        text = body

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            merchant = match.group(1).strip()
            # Clean up merchant name
            merchant = re.sub(r'\s+', ' ', merchant)
            merchant = merchant.strip('.,;:')
            if len(merchant) > 2:  # Avoid very short matches
                return merchant[:50]  # Limit length

    # Fallback: try to extract from subject
    if merchant_from != 'subject':
        for pattern in patterns:
            match = re.search(pattern, subject, re.IGNORECASE)
            if match:
                merchant = match.group(1).strip()
                merchant = re.sub(r'\s+', ' ', merchant)
                merchant = merchant.strip('.,;:')
                if len(merchant) > 2:
                    return merchant[:50]

    # Last resort: use sender domain
    return extract_domain_name(from_addr)


def extract_domain_name(email_addr: str) -> str:
    """Extract readable name from email address domain."""
    # Extract email from "Name <email@domain.com>" format
    match = re.search(r'<([^>]+)>', email_addr)
    if match:
        email_addr = match.group(1)

    # Get domain part
    if '@' in email_addr:
        domain = email_addr.split('@')[1]
    else:
        domain = email_addr

    # Extract base name from domain
    parts = domain.split('.')
    if len(parts) >= 2:
        # Use the second-level domain (e.g., 'razorpay' from 'razorpay.com')
        name = parts[-2]
    else:
        name = parts[0]

    # Capitalize
    return name.capitalize()


def extract_status(
    subject: str,
    body: str,
    rule: dict
) -> str:
    """
    Determine payment status (success/failed).

    Args:
        subject: Email subject
        body: Email body
        rule: Rule dict with status or status_patterns

    Returns:
        'success' or 'failed'
    """
    # Check if rule has fixed status
    if 'status' in rule:
        return rule['status']

    # Check status patterns
    status_patterns = rule.get('status_patterns', {})
    text = f"{subject} {body}"

    # Check for failed first (more specific)
    if 'failed' in status_patterns:
        if re.search(status_patterns['failed'], text, re.IGNORECASE):
            return 'failed'

    # Check for success
    if 'success' in status_patterns:
        if re.search(status_patterns['success'], text, re.IGNORECASE):
            return 'success'

    # Default to success (most payment notifications are for successful transactions)
    return 'success'


def parse_email_date(message) -> Optional[str]:
    """
    Parse date from email message.

    Args:
        message: Email message object

    Returns:
        ISO format date string or None
    """
    date_str = message.get('date')
    if not date_str:
        return None

    try:
        dt = parsedate_to_datetime(date_str)
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    except Exception:
        # Try common date formats
        formats = [
            '%a, %d %b %Y %H:%M:%S %z',
            '%d %b %Y %H:%M:%S %z',
            '%Y-%m-%d %H:%M:%S',
        ]
        for fmt in formats:
            try:
                from datetime import datetime
                dt = datetime.strptime(date_str.strip(), fmt)
                return dt.strftime('%Y-%m-%d %H:%M:%S')
            except ValueError:
                continue

    return None


def get_email_body(message) -> Tuple[str, str]:
    """
    Extract plain text and HTML body from email message.

    Args:
        message: Email message object

    Returns:
        Tuple of (plain_text, html_text)
    """
    plain_text = ""
    html_text = ""

    if message.is_multipart():
        for part in message.walk():
            content_type = part.get_content_type()
            try:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or 'utf-8'
                    try:
                        text = payload.decode(charset, errors='replace')
                    except Exception:
                        text = payload.decode('utf-8', errors='replace')

                    if content_type == 'text/plain':
                        plain_text += text
                    elif content_type == 'text/html':
                        html_text += text
            except Exception:
                continue
    else:
        content_type = message.get_content_type()
        try:
            payload = message.get_payload(decode=True)
            if payload:
                charset = message.get_content_charset() or 'utf-8'
                try:
                    text = payload.decode(charset, errors='replace')
                except Exception:
                    text = payload.decode('utf-8', errors='replace')

                if content_type == 'text/plain':
                    plain_text = text
                elif content_type == 'text/html':
                    html_text = text
        except Exception:
            pass

    # If no plain text but have HTML, convert it
    if not plain_text and html_text:
        plain_text = html_to_text(html_text)

    return plain_text, html_text
