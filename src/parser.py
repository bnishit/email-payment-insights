"""
Generic rule-based email parser for payment notifications.

Supports both regex-based extraction and optional AI-powered extraction
for improved accuracy with diverse email formats.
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

    Optionally uses AI for extraction when configured.
    """

    def __init__(
        self,
        rules: Dict = None,
        custom_rules: Dict = None,
        providers: List[str] = None,
        ai_client=None,
        ai_features: List[str] = None,
        fallback_to_regex: bool = True
    ):
        """
        Initialize parser with rules and optional AI client.

        Args:
            rules: Base rules dict (defaults to PAYMENT_RULES)
            custom_rules: Additional custom rules to merge
            providers: List of provider keys to limit parsing to
            ai_client: Optional OpenRouterClient for AI-powered extraction
            ai_features: List of enabled AI features (e.g., ['extraction'])
            fallback_to_regex: Whether to use regex if AI fails
        """
        self.rules = rules or PAYMENT_RULES.copy()

        if custom_rules:
            self.rules.update(custom_rules)

        self.providers = providers
        self.ai_client = ai_client
        self.ai_features = ai_features or []
        self.fallback_to_regex = fallback_to_regex

        self._stats = {
            'total_emails': 0,
            'payments_found': 0,
            'by_source': {},
            'ai_extracted': 0,
            'regex_extracted': 0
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

        Uses AI extraction first if enabled, then falls back to regex.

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

        # Try AI extraction first if enabled
        if self.ai_client and 'extraction' in self.ai_features:
            ai_result = self._extract_with_ai(subject, body, from_addr, message)
            if ai_result:
                self._stats['ai_extracted'] += 1
                return ai_result
            # If AI fails and fallback is disabled, return None
            if not self.fallback_to_regex:
                return None

        # Regex-based extraction
        result = self._extract_with_rules(subject, body, html, from_addr, message)
        if result:
            self._stats['regex_extracted'] += 1
        return result

    def _extract_with_ai(
        self,
        subject: str,
        body: str,
        from_addr: str,
        message
    ) -> Optional[Dict[str, Any]]:
        """
        Extract payment using AI.

        Args:
            subject: Email subject
            body: Email body text
            from_addr: Sender email address
            message: Email message object

        Returns:
            Payment dict or None if extraction fails
        """
        try:
            result = self.ai_client.extract_payment(subject, body, from_addr)
            if result and result.get('amount') and result['amount'] > 0:
                return {
                    'source': 'AI Extracted',
                    'source_key': 'ai',
                    'merchant': result.get('merchant', 'Unknown'),
                    'amount': result['amount'],
                    'status': result.get('status', 'success'),
                    'date': parse_email_date(message),
                    'subject': subject[:100],
                    'ai_confidence': result.get('confidence', 0.5),
                    'extraction_method': 'ai'
                }
        except Exception:
            pass
        return None

    def _extract_with_rules(
        self,
        subject: str,
        body: str,
        html: str,
        from_addr: str,
        message
    ) -> Optional[Dict[str, Any]]:
        """
        Extract payment using rule-based regex patterns.

        Args:
            subject: Email subject
            body: Email body text
            html: HTML body
            from_addr: Sender email address
            message: Email message object

        Returns:
            Payment dict or None if no match found
        """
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
                    'subject': subject[:100],
                    'extraction_method': 'regex'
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
