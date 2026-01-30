"""
Interactive rule builder for creating custom payment parsing rules.

Provides a CLI interface for users to create custom rules without
needing to write regex patterns manually.
"""

import re
import sys
from typing import Dict, List, Optional, Any

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


def build_rule_interactive(ai_client=None) -> Optional[Dict[str, Any]]:
    """
    Interactive CLI to create a custom parsing rule.

    Guides the user through creating a rule configuration by
    collecting samples and either using AI to generate patterns
    or helping construct them manually.

    Args:
        ai_client: Optional OpenRouterClient for AI-assisted rule generation

    Returns:
        Rule dict ready for YAML, or None if cancelled
    """
    print("\n" + "=" * 50)
    print("  Custom Rule Builder")
    print("=" * 50)
    print("\nThis wizard helps you create a custom rule for parsing")
    print("payment emails from a new source.\n")

    # Get basic info
    name = input("Provider name (e.g., 'My Bank'): ").strip()
    if not name:
        print("Cancelled - provider name is required.")
        return None

    key = input("Rule key (e.g., 'my_bank', lowercase with underscores): ").strip()
    if not key:
        key = name.lower().replace(' ', '_').replace('-', '_')
        key = re.sub(r'[^a-z0-9_]', '', key)
        print(f"  Using key: {key}")

    # Get sender patterns
    print("\n--- Sender Patterns ---")
    print("Enter email domains that send these notifications.")
    print("Example: mybank.com, alerts.mybank.in")
    senders_input = input("Domains (comma-separated): ").strip()
    sender_patterns = [
        s.strip().lower()
        for s in senders_input.split(',')
        if s.strip()
    ]

    if not sender_patterns:
        print("Warning: No sender patterns - rule will match all senders.")

    # Get sample emails
    print("\n--- Sample Emails ---")
    print("Paste 3-5 sample email subjects that contain payment amounts.")
    print("These help generate accurate patterns.")
    print("(Enter empty line when done)\n")

    samples = []
    sample_bodies = []
    i = 1
    while len(samples) < 5:
        subject = input(f"  Subject {i}: ").strip()
        if not subject:
            if len(samples) >= 1:
                break
            print("  Please provide at least one sample subject.")
            continue

        samples.append(subject)

        # Optionally get body sample
        body = input(f"  Body excerpt (optional, press Enter to skip): ").strip()
        sample_bodies.append(body)
        i += 1

    if not samples:
        print("Cancelled - at least one sample is required.")
        return None

    # Try AI-assisted rule generation
    if ai_client and ai_client.is_available():
        print("\n  Generating patterns with AI...")
        sample_emails = [
            {
                'subject': subj,
                'from': sender_patterns[0] if sender_patterns else '',
                'body': body
            }
            for subj, body in zip(samples, sample_bodies)
        ]

        rule = ai_client.suggest_rule(sample_emails)
        if rule:
            rule['name'] = name
            if sender_patterns:
                rule['sender_patterns'] = sender_patterns

            print("\n  AI generated rule configuration.")
            print("\n--- Generated Patterns ---")
            for key_name in ['subject_patterns', 'amount_patterns', 'merchant_patterns']:
                if key_name in rule:
                    print(f"  {key_name}:")
                    for p in rule[key_name]:
                        print(f"    - {p}")

            confirm = input("\n  Use these patterns? [Y/n]: ").strip().lower()
            if confirm != 'n':
                return {key: rule}
            print("  Falling back to manual pattern creation...")
    else:
        if ai_client is None:
            print("\n  (AI not available - using manual pattern creation)")

    # Manual pattern creation
    print("\n--- Pattern Configuration ---")

    # Amount patterns
    print("\nThe tool needs to find the payment amount in emails.")
    print("Common amount formats: ₹1,234.56, Rs.1234, INR 1,234")

    # Try to auto-detect amount format from samples
    detected_amounts = []
    amount_regex = r'(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{2})?)'
    for sample in samples:
        matches = re.findall(amount_regex, sample, re.IGNORECASE)
        detected_amounts.extend(matches)

    if detected_amounts:
        print(f"\n  Detected amounts in samples: {', '.join(detected_amounts)}")
        use_default = input("  Use standard amount patterns? [Y/n]: ").strip().lower()
        if use_default != 'n':
            amount_patterns = [
                r'₹\s*([\d,]+(?:\.\d{2})?)',
                r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
                r'INR\s*([\d,]+(?:\.\d{2})?)'
            ]
        else:
            amount_patterns = _get_custom_patterns("amount")
    else:
        print("\n  Could not detect amounts in samples.")
        amount_patterns = _get_custom_patterns("amount")

    # Amount source
    print("\n  Where is the amount typically found?")
    print("    1. subject (most common)")
    print("    2. body")
    print("    3. html")
    source_choice = input("  Choice [1]: ").strip() or "1"
    amount_source = {'1': 'subject', '2': 'body', '3': 'html'}.get(source_choice, 'subject')

    # Subject patterns (for identifying the email type)
    print("\n--- Subject Identification ---")
    print("Enter regex patterns to identify these emails by subject.")
    print("Leave empty to use amount patterns for identification.")

    subject_patterns = _get_custom_patterns("subject", optional=True)
    if not subject_patterns:
        # Use amount patterns as subject patterns
        subject_patterns = amount_patterns.copy()

    # Merchant extraction
    print("\n--- Merchant Extraction ---")
    print("How should the merchant/payee name be determined?")
    print("  1. fixed - Always use a specific name (e.g., 'Amazon')")
    print("  2. subject - Extract from email subject")
    print("  3. body - Extract from email body")
    print("  4. sender - Use sender email domain")

    merchant_choice = input("  Choice [1]: ").strip() or "1"
    merchant_from = {
        '1': 'fixed', '2': 'subject', '3': 'body', '4': 'sender'
    }.get(merchant_choice, 'fixed')

    merchant_value = None
    merchant_patterns = []

    if merchant_from == 'fixed':
        merchant_value = input(f"  Fixed merchant name [{name}]: ").strip() or name
    elif merchant_from in ('subject', 'body'):
        print("\n  Enter regex patterns to extract merchant name.")
        print("  Pattern should have a capture group for the name.")
        print("  Example: (?:to|at)\\s+([A-Za-z0-9][A-Za-z0-9\\s&\\-\\.]+)")
        merchant_patterns = _get_custom_patterns("merchant", optional=True)
        if not merchant_patterns:
            merchant_patterns = [
                r'(?:to|at|from)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+for|\.|$)'
            ]
            print(f"  Using default pattern: {merchant_patterns[0]}")

    # Status
    print("\n--- Transaction Status ---")
    print("  1. Always success (most common)")
    print("  2. Always failed")
    print("  3. Detect from email content")

    status_choice = input("  Choice [1]: ").strip() or "1"

    status = None
    status_patterns = None

    if status_choice == '1':
        status = 'success'
    elif status_choice == '2':
        status = 'failed'
    else:
        print("\n  Enter patterns to detect success/failed status.")
        success_pattern = input("  Success pattern (e.g., 'successful|completed'): ").strip()
        failed_pattern = input("  Failed pattern (e.g., 'failed|declined'): ").strip()
        if success_pattern or failed_pattern:
            status_patterns = {}
            if success_pattern:
                status_patterns['success'] = success_pattern
            if failed_pattern:
                status_patterns['failed'] = failed_pattern
        else:
            status = 'success'

    # Priority
    print("\n--- Priority ---")
    print("  Lower number = higher priority (checked first)")
    print("  Recommended: 2 for banks, 3 for wallets, 4 for merchants")
    priority_input = input("  Priority [3]: ").strip()
    try:
        priority = int(priority_input) if priority_input else 3
    except ValueError:
        priority = 3

    # Build rule
    rule = {
        'name': name,
        'sender_patterns': sender_patterns,
        'subject_patterns': subject_patterns,
        'amount_patterns': amount_patterns,
        'amount_source': amount_source,
        'merchant_from': merchant_from,
        'priority': priority
    }

    if merchant_value:
        rule['merchant_value'] = merchant_value
    if merchant_patterns:
        rule['merchant_patterns'] = merchant_patterns
    if status:
        rule['status'] = status
    if status_patterns:
        rule['status_patterns'] = status_patterns

    return {key: rule}


def _get_custom_patterns(pattern_type: str, optional: bool = False) -> List[str]:
    """Get custom regex patterns from user input."""
    patterns = []
    print(f"\n  Enter {pattern_type} patterns (one per line, empty line to finish):")
    if optional:
        print("  (Press Enter to skip)")

    while True:
        pattern = input("    Pattern: ").strip()
        if not pattern:
            if patterns or optional:
                break
            print("    At least one pattern is required.")
            continue

        # Validate regex
        try:
            re.compile(pattern)
            patterns.append(pattern)
        except re.error as e:
            print(f"    Invalid regex: {e}")
            continue

    return patterns


def save_rule_to_file(rule: Dict[str, Any], filepath: str) -> bool:
    """
    Save rule configuration to YAML file.

    Args:
        rule: Rule dict with key and configuration
        filepath: Path to save the YAML file

    Returns:
        True if saved successfully
    """
    if not HAS_YAML:
        print("Error: PyYAML is required to save rules.")
        print("Install with: pip install pyyaml")
        return False

    try:
        with open(filepath, 'w') as f:
            yaml.dump(rule, f, default_flow_style=False, sort_keys=False)
        return True
    except Exception as e:
        print(f"Error saving rule: {e}")
        return False


def test_rule_against_samples(
    rule: Dict[str, Any],
    samples: List[str]
) -> List[Dict[str, Any]]:
    """
    Test a rule against sample subjects.

    Args:
        rule: Rule configuration dict
        samples: List of sample email subjects

    Returns:
        List of extraction results
    """
    results = []
    key = list(rule.keys())[0]
    config = rule[key]

    amount_patterns = config.get('amount_patterns', [])

    for subject in samples:
        result = {
            'subject': subject,
            'matched': False,
            'amount': None
        }

        # Check subject patterns
        for pattern in config.get('subject_patterns', []):
            if re.search(pattern, subject, re.IGNORECASE):
                result['matched'] = True
                break

        # Try to extract amount
        for pattern in amount_patterns:
            match = re.search(pattern, subject, re.IGNORECASE)
            if match:
                try:
                    amount_str = match.group(1).replace(',', '')
                    result['amount'] = float(amount_str)
                    break
                except (ValueError, IndexError):
                    pass

        results.append(result)

    return results


def run_rule_builder(ai_client=None, output_path: str = None):
    """
    Run the interactive rule builder and optionally save the result.

    Args:
        ai_client: Optional AI client for assisted generation
        output_path: Optional path to save the rule YAML
    """
    rule = build_rule_interactive(ai_client)

    if not rule:
        print("\nRule creation cancelled.")
        return

    key = list(rule.keys())[0]
    config = rule[key]

    # Display summary
    print("\n" + "=" * 50)
    print("  Rule Summary")
    print("=" * 50)
    print(f"\n  Key: {key}")
    print(f"  Name: {config['name']}")
    print(f"  Senders: {', '.join(config.get('sender_patterns', ['any']))}")
    print(f"  Amount source: {config.get('amount_source', 'subject')}")
    print(f"  Merchant from: {config.get('merchant_from', 'fixed')}")
    print(f"  Priority: {config.get('priority', 0)}")

    # Determine save path
    if not output_path:
        default_path = f"config/{key}_rule.yaml"
        output_path = input(f"\n  Save to [{default_path}]: ").strip() or default_path

    if save_rule_to_file(rule, output_path):
        print(f"\n  Saved to: {output_path}")
        print("\n  To use this rule, run:")
        print(f"    python run.py your.mbox --rules {output_path}")
    else:
        # Print YAML to console as fallback
        print("\n  Rule configuration (copy to your rules file):")
        print("  " + "-" * 40)
        if HAS_YAML:
            print(yaml.dump(rule, default_flow_style=False))
        else:
            print(f"  {rule}")


if __name__ == '__main__':
    run_rule_builder()
