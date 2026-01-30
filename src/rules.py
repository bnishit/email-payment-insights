"""
Built-in payment provider rules for email parsing.

Each rule defines:
- name: Display name for the provider
- sender_patterns: List of domain patterns to match sender email
- subject_patterns: Regex patterns to match and extract from subject
- amount_patterns: Regex patterns to extract amount
- amount_source: Where to look for amount ('subject', 'body', 'html')
- merchant_from: Where to extract merchant ('subject', 'body')
- merchant_patterns: Regex patterns to extract merchant name
- status_patterns: Dict mapping status to regex patterns
- status: Default status if no pattern matching needed
- priority: Lower = higher priority (default 0)
"""

PAYMENT_RULES = {
    'razorpay': {
        'name': 'Razorpay',
        'sender_patterns': ['razorpay.com'],
        'subject_patterns': [
            r'payment\s+(successful|failed)\s+for\s+(.+)',
            r'payment\s+(successful|failed)',
            r'transaction\s+(successful|failed)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'html',
        'merchant_from': 'subject',
        'merchant_patterns': [
            r'for\s+(.+?)(?:\s*-|\s*$)',
        ],
        'status_patterns': {
            'success': r'successful|completed|received',
            'failed': r'failed|declined|rejected'
        },
        'priority': 1
    },

    'hdfc': {
        'name': 'HDFC Bank',
        'sender_patterns': ['hdfcbank.com', 'hdfc.com', 'hdfcbank.net'],
        'subject_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)\s+(?:has been |is )?debited',
            r'INR\s*([\d,]+(?:\.\d{2})?)\s+(?:has been |is )?debited',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)\s+(?:has been |is )?debited',
            r'(?:debit|credit)\s+alert',
            r'transaction\s+alert',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'body',
        'merchant_patterns': [
            r'(?:to|at|towards)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+dated|\s+ref|\.|$)',
            r'VPA\s+([a-zA-Z0-9@\.\-]+)',
            r'UPI\s+(?:to\s+)?([A-Za-z0-9][A-Za-z0-9\s&\-\.]+)',
        ],
        'status': 'success',
        'priority': 2
    },

    'icici': {
        'name': 'ICICI Bank',
        'sender_patterns': ['icicibank.com', 'icici.com'],
        'subject_patterns': [
            r'(?:Debit|Credit)\s+Alert.*₹\s*([\d,]+)',
            r'(?:Debit|Credit)\s+Alert.*Rs\.?\s*([\d,]+)',
            r'(?:Debit|Credit)\s+Alert.*INR\s*([\d,]+)',
            r'₹\s*([\d,]+(?:\.\d{2})?)\s+(?:debited|credited)',
            r'transaction\s+alert',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'body',
        'merchant_patterns': [
            r'(?:to|at|Info)\s*[:\-]?\s*([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+dated|\.|$)',
        ],
        'status': 'success',
        'priority': 2
    },

    'sbi': {
        'name': 'SBI',
        'sender_patterns': ['sbi.co.in', 'onlinesbi.com', 'sbicard.com'],
        'subject_patterns': [
            r'(?:debited|credited).*₹\s*([\d,]+)',
            r'(?:debited|credited).*Rs\.?\s*([\d,]+)',
            r'(?:debited|credited).*INR\s*([\d,]+)',
            r'₹\s*([\d,]+(?:\.\d{2})?)\s+(?:debited|credited)',
            r'transaction\s+alert',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'body',
        'merchant_patterns': [
            r'(?:to|at)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+dated|\.|$)',
        ],
        'status': 'success',
        'priority': 2
    },

    'axis': {
        'name': 'Axis Bank',
        'sender_patterns': ['axisbank.com', 'axisb.com'],
        'subject_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)\s+(?:debited|spent|credited)',
            r'(?:debited|spent|credited).*₹\s*([\d,]+)',
            r'transaction\s+alert',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'body',
        'merchant_patterns': [
            r'(?:to|at|towards)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+dated|\.|$)',
        ],
        'status': 'success',
        'priority': 2
    },

    'kotak': {
        'name': 'Kotak Bank',
        'sender_patterns': ['kotak.com', 'kotakbank.com'],
        'subject_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)\s+(?:debited|credited)',
            r'(?:debited|credited).*₹\s*([\d,]+)',
            r'transaction\s+(?:alert|notification)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'body',
        'merchant_patterns': [
            r'(?:to|at)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+dated|\.|$)',
        ],
        'status': 'success',
        'priority': 2
    },

    'phonepe': {
        'name': 'PhonePe',
        'sender_patterns': ['phonepe.in', 'phonepe.com'],
        'subject_patterns': [
            r'(?:sent|received|paid)\s+₹\s*([\d,]+)',
            r'₹\s*([\d,]+).*(?:sent|received|paid)',
            r'payment\s+(?:successful|received|sent)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'subject',
        'merchant_patterns': [
            r'(?:to|from)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+for|\.|$)',
        ],
        'status': 'success',
        'priority': 3
    },

    'paytm': {
        'name': 'Paytm',
        'sender_patterns': ['paytm.com', 'paytmbank.com'],
        'subject_patterns': [
            r'payment.*₹\s*([\d,]+)',
            r'₹\s*([\d,]+).*payment',
            r'(?:sent|received)\s+₹\s*([\d,]+)',
            r'transaction\s+(?:successful|alert)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'body',
        'merchant_patterns': [
            r'(?:to|from)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+for|\.|$)',
        ],
        'status_patterns': {
            'success': r'successful|completed|sent|received',
            'failed': r'failed|declined'
        },
        'priority': 3
    },

    'googlepay': {
        'name': 'Google Pay',
        'sender_patterns': ['google.com', 'googlemail.com'],
        'subject_patterns': [
            r'(?:You |)(?:sent|received|paid)\s+₹\s*([\d,]+)',
            r'₹\s*([\d,]+).*(?:sent|received|paid)',
            r'Google Pay.*₹\s*([\d,]+)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'subject',
        'merchant_patterns': [
            r'(?:to|from)\s+([A-Za-z0-9][A-Za-z0-9\s&\-\.]+?)(?:\s+on|\s+for|\.|$)',
        ],
        'status': 'success',
        'priority': 3
    },

    'amazon': {
        'name': 'Amazon',
        'sender_patterns': ['amazon.in', 'amazon.com', 'amazonpay.in'],
        'subject_patterns': [
            r'order.*₹\s*([\d,]+)',
            r'₹\s*([\d,]+).*order',
            r'payment.*₹\s*([\d,]+)',
            r'your\s+order\s+(?:of\s+)?₹\s*([\d,]+)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'fixed',
        'merchant_value': 'Amazon',
        'status': 'success',
        'priority': 4
    },

    'flipkart': {
        'name': 'Flipkart',
        'sender_patterns': ['flipkart.com'],
        'subject_patterns': [
            r'order.*₹\s*([\d,]+)',
            r'₹\s*([\d,]+).*order',
            r'payment.*₹\s*([\d,]+)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'fixed',
        'merchant_value': 'Flipkart',
        'status': 'success',
        'priority': 4
    },

    'swiggy': {
        'name': 'Swiggy',
        'sender_patterns': ['swiggy.in', 'swiggy.com'],
        'subject_patterns': [
            r'order.*₹\s*([\d,]+)',
            r'₹\s*([\d,]+)',
            r'payment.*successful',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'fixed',
        'merchant_value': 'Swiggy',
        'status': 'success',
        'priority': 4
    },

    'zomato': {
        'name': 'Zomato',
        'sender_patterns': ['zomato.com'],
        'subject_patterns': [
            r'order.*₹\s*([\d,]+)',
            r'₹\s*([\d,]+)',
            r'payment.*successful',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'fixed',
        'merchant_value': 'Zomato',
        'status': 'success',
        'priority': 4
    },

    'uber': {
        'name': 'Uber',
        'sender_patterns': ['uber.com', 'ubereats.com'],
        'subject_patterns': [
            r'trip.*₹\s*([\d,]+)',
            r'₹\s*([\d,]+).*trip',
            r'ride.*₹\s*([\d,]+)',
            r'order.*₹\s*([\d,]+)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'fixed',
        'merchant_value': 'Uber',
        'status': 'success',
        'priority': 4
    },

    'ola': {
        'name': 'Ola',
        'sender_patterns': ['olacabs.com', 'olamoney.com'],
        'subject_patterns': [
            r'trip.*₹\s*([\d,]+)',
            r'₹\s*([\d,]+).*trip',
            r'ride.*₹\s*([\d,]+)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'fixed',
        'merchant_value': 'Ola',
        'status': 'success',
        'priority': 4
    },

    # Generic fallback - matches any email with ₹/Rs/INR amount
    'generic': {
        'name': 'Other',
        'sender_patterns': [],  # match any sender
        'subject_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_patterns': [
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            r'INR\s*([\d,]+(?:\.\d{2})?)',
        ],
        'amount_source': 'subject',
        'merchant_from': 'sender',  # use sender domain as merchant
        'status': 'success',
        'priority': 999  # lowest priority, try last
    }
}


def get_sorted_rules(rules=None, providers=None):
    """
    Return rules sorted by priority.

    Args:
        rules: Dict of rules (defaults to PAYMENT_RULES)
        providers: Optional list of provider keys to filter

    Returns:
        List of (rule_key, rule_dict) tuples sorted by priority
    """
    if rules is None:
        rules = PAYMENT_RULES

    if providers:
        rules = {k: v for k, v in rules.items() if k in providers}

    return sorted(
        rules.items(),
        key=lambda x: x[1].get('priority', 0)
    )
