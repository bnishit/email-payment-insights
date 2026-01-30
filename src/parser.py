"""
Generic rule-based email parser for payment notifications.
"""

import mailbox
import re
from typing import List, Dict, Optional, Any

from .rules import PAYMENT_RULES, get_sorted_rules
from .extractors import (
    extract_amount_from_sources,
    extract_merchant,
    extract_status,
    parse_email_date,
    get_email_body,
)


class PaymentParser:
    """
    Rule-based parser for extracting payment information from emails.

    Supports multiple payment providers through configurable rules.
    Rules are tried in priority order until one matches.
    """

    def __init__(
        self,
        rules: Dict = None,
        custom_rules: Dict = None,
        providers: List[str] = None
    ):
        """
        Initialize parser with rules.

        Args:
            rules: Base rules dict (defaults to PAYMENT_RULES)
            custom_rules: Additional custom rules to merge
            providers: List of provider keys to limit parsing to
        """
        self.rules = rules or PAYMENT_RULES.copy()

        if custom_rules:
            self.rules.update(custom_rules)

        self.providers = providers
        self._stats = {
            'total_emails': 0,
            'payments_found': 0,
            'by_source': {}
        }

    def parse_mbox(self, mbox_path: str) -> List[Dict[str, Any]]:
        """
        Parse mbox file and return list of payment records.

        Args:
            mbox_path: Path to mbox file

        Returns:
            List of payment dicts with keys:
                - source: Provider name
                - merchant: Merchant/payee name
                - amount: Float amount
                - status: 'success' or 'failed'
                - date: ISO format date string
                - subject: Original email subject
        """
        payments = []

        try:
            mbox = mailbox.mbox(mbox_path)
        except Exception as e:
            raise ValueError(f"Failed to open mbox file: {e}")

        for message in mbox:
            self._stats['total_emails'] += 1
            payment = self.extract_payment(message)
            if payment:
                payments.append(payment)
                self._stats['payments_found'] += 1
                source = payment['source']
                self._stats['by_source'][source] = \
                    self._stats['by_source'].get(source, 0) + 1

        return payments

    def extract_payment(self, message) -> Optional[Dict[str, Any]]:
        """
        Try to extract payment info from a single email message.

        Args:
            message: Email message object

        Returns:
            Payment dict or None if no payment found
        """
        subject = message.get('subject', '') or ''
        from_addr = message.get('from', '') or ''

        # Decode subject if encoded
        subject = self._decode_header(subject)

        # Get email body
        body, html = get_email_body(message)

        # Try each rule in priority order
        for rule_name, rule in get_sorted_rules(self.rules, self.providers):
            if self._matches_rule(subject, from_addr, rule):
                amount = extract_amount_from_sources(subject, body, html, rule)

                # Skip if no valid amount found
                if amount is None or amount <= 0:
                    continue

                merchant = extract_merchant(subject, body, from_addr, rule)
                status = extract_status(subject, body, rule)
                date = parse_email_date(message)

                return {
                    'source': rule['name'],
                    'source_key': rule_name,
                    'merchant': merchant,
                    'amount': amount,
                    'status': status,
                    'date': date,
                    'subject': subject[:100],  # Truncate long subjects
                }

        return None

    def _matches_rule(self, subject: str, from_addr: str, rule: dict) -> bool:
        """
        Check if email matches a rule's criteria.

        Args:
            subject: Email subject
            from_addr: Sender email address
            rule: Rule dict to check

        Returns:
            True if rule matches
        """
        # Check sender patterns
        sender_patterns = rule.get('sender_patterns', [])
        if sender_patterns:  # If patterns specified, must match
            sender_match = any(
                pattern.lower() in from_addr.lower()
                for pattern in sender_patterns
            )
            if not sender_match:
                return False

        # Check subject patterns
        subject_patterns = rule.get('subject_patterns', [])
        for pattern in subject_patterns:
            if re.search(pattern, subject, re.IGNORECASE):
                return True

        return False

    def _decode_header(self, header: str) -> str:
        """Decode email header if it's encoded."""
        if not header:
            return ''

        try:
            from email.header import decode_header
            decoded_parts = decode_header(header)
            result = []
            for part, charset in decoded_parts:
                if isinstance(part, bytes):
                    charset = charset or 'utf-8'
                    try:
                        result.append(part.decode(charset, errors='replace'))
                    except Exception:
                        result.append(part.decode('utf-8', errors='replace'))
                else:
                    result.append(part)
            return ' '.join(result)
        except Exception:
            return header

    def get_stats(self) -> Dict[str, Any]:
        """Return parsing statistics."""
        return self._stats.copy()


def load_custom_rules(yaml_path: str) -> Dict:
    """
    Load custom rules from YAML file.

    Args:
        yaml_path: Path to YAML rules file

    Returns:
        Dict of custom rules
    """
    try:
        import yaml
    except ImportError:
        raise ImportError(
            "PyYAML is required for custom rules. "
            "Install with: pip install pyyaml"
        )

    with open(yaml_path, 'r') as f:
        return yaml.safe_load(f) or {}
