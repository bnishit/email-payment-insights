"""
Merchant categorization - maps merchants to spending categories.

Supports both regex-based pattern matching and optional AI-powered
categorization for better handling of new/unusual merchants.
"""

import re
from typing import Dict, List, Optional

# Category definitions with pattern matching
CATEGORY_PATTERNS = {
    'Food & Dining': [
        r'swiggy', r'zomato', r'uber\s*eats', r'dominos', r'pizza\s*hut',
        r'mcdonalds', r'mcd', r'burger\s*king', r'kfc', r'subway',
        r'starbucks', r'cafe\s*coffee', r'ccd', r'dunkin', r'baskin',
        r'restaurant', r'cafe', r'bistro', r'kitchen', r'food',
        r'biryani', r'dine', r'eatery', r'barbeque', r'bbq',
        r'haldiram', r'bikanervala', r'chai', r'tea',
    ],
    'Shopping': [
        r'amazon', r'flipkart', r'myntra', r'ajio', r'nykaa',
        r'meesho', r'snapdeal', r'shopclues', r'paytm\s*mall',
        r'reliance\s*digital', r'croma', r'vijay\s*sales',
        r'decathlon', r'h\s*&\s*m', r'zara', r'uniqlo',
        r'lifestyle', r'pantaloons', r'westside', r'max\s*fashion',
        r'shoppers\s*stop', r'central', r'big\s*bazaar',
        r'dmart', r'more\s*retail', r'spencer',
    ],
    'Transport': [
        r'uber', r'ola', r'rapido', r'blabla', r'meru',
        r'metro', r'irctc', r'railway', r'redbus', r'abhibus',
        r'makemytrip', r'goibibo', r'cleartrip', r'yatra',
        r'indigo', r'spicejet', r'air\s*india', r'vistara',
        r'akasa', r'go\s*first', r'airline',
        r'petrol', r'diesel', r'fuel', r'hp\s*petroleum',
        r'indian\s*oil', r'bharat\s*petroleum', r'shell',
    ],
    'Entertainment': [
        r'netflix', r'prime\s*video', r'hotstar', r'disney',
        r'zee5', r'sonyliv', r'voot', r'jiocinema',
        r'spotify', r'gaana', r'wynk', r'youtube\s*premium',
        r'bookmyshow', r'paytm\s*insider', r'pvr', r'inox',
        r'cinepolis', r'multiplex', r'movie', r'cinema',
        r'gaming', r'steam', r'playstation', r'xbox',
    ],
    'Bills & Utilities': [
        r'electricity', r'electric', r'power', r'bescom',
        r'water\s*bill', r'gas\s*bill', r'piped\s*gas',
        r'internet', r'broadband', r'wifi', r'jio\s*fiber',
        r'airtel\s*xstream', r'act\s*fibernet', r'hathway',
        r'mobile\s*recharge', r'prepaid', r'postpaid',
        r'dth', r'tata\s*sky', r'dish\s*tv', r'airtel\s*dth',
        r'maintenance', r'society', r'housing',
    ],
    'Health & Fitness': [
        r'pharmacy', r'medical', r'medicine', r'apollo',
        r'netmeds', r'pharmeasy', r'1mg', r'medplus',
        r'hospital', r'clinic', r'doctor', r'diagnostic',
        r'lab', r'pathology', r'thyrocare', r'lal\s*path',
        r'gym', r'fitness', r'cult\.fit', r'gold\'s\s*gym',
        r'yoga', r'wellness', r'spa', r'salon',
    ],
    'Education': [
        r'school', r'college', r'university', r'institute',
        r'academy', r'coaching', r'tuition', r'classes',
        r'byju', r'unacademy', r'vedantu', r'toppr',
        r'coursera', r'udemy', r'skillshare', r'linkedin\s*learning',
        r'book', r'library', r'stationery',
    ],
    'Insurance': [
        r'insurance', r'lic', r'hdfc\s*life', r'icici\s*prudential',
        r'max\s*life', r'sbi\s*life', r'bajaj\s*allianz',
        r'policy', r'premium', r'health\s*cover',
    ],
    'Investment': [
        r'mutual\s*fund', r'sip', r'zerodha', r'groww',
        r'upstox', r'angel\s*one', r'motilal', r'icicidirect',
        r'demat', r'trading', r'stock', r'share',
        r'gold', r'sovereign', r'bond',
    ],
    'Subscription': [
        r'subscription', r'membership', r'annual\s*plan',
        r'monthly\s*plan', r'premium\s*plan',
    ],
    'Rent & Housing': [
        r'rent', r'lease', r'nobroker', r'housing\.com',
        r'magicbricks', r'99acres', r'property',
        r'furniture', r'urban\s*ladder', r'pepperfry', r'ikea',
    ],
    'Travel & Vacation': [
        r'hotel', r'oyo', r'treebo', r'fab\s*hotels',
        r'marriott', r'taj', r'oberoi', r'radisson',
        r'airbnb', r'booking\.com', r'agoda', r'trivago',
        r'tour', r'vacation', r'holiday', r'trip',
    ],
    'Personal Care': [
        r'grooming', r'haircut', r'parlour', r'parlor',
        r'beauty', r'cosmetic', r'skincare',
        r'urbanclap', r'urban\s*company',
    ],
    'Donation & Charity': [
        r'donation', r'charity', r'ngo', r'foundation',
        r'relief\s*fund', r'pm\s*cares', r'covid\s*relief',
    ],
    'Government': [
        r'challan', r'tax', r'gst', r'income\s*tax',
        r'passport', r'visa', r'government', r'municipal',
    ],
}


def categorize_merchant(merchant: str, ai_client=None) -> str:
    """
    Categorize a merchant into a spending category.

    Uses regex pattern matching first, then falls back to AI
    categorization if available and regex returns 'Other'.

    Args:
        merchant: Merchant name
        ai_client: Optional OpenRouterClient for AI categorization

    Returns:
        Category name
    """
    merchant_lower = merchant.lower()

    # Try regex patterns first
    for category, patterns in CATEGORY_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, merchant_lower):
                return category

    # If regex returns 'Other' and AI is available, try AI
    if ai_client:
        try:
            ai_category = ai_client.categorize_merchant(merchant)
            if ai_category and ai_category != 'Other':
                return ai_category
        except Exception:
            pass

    return 'Other'


def categorize_payments(payments: list, ai_client=None, use_ai: bool = False) -> list:
    """
    Add category field to each payment record.

    Args:
        payments: List of payment dicts
        ai_client: Optional OpenRouterClient for AI categorization
        use_ai: Whether to use AI for 'Other' categories

    Returns:
        Same list with 'category' field added to each payment
    """
    # First pass: regex categorization
    uncategorized_merchants = set()
    for payment in payments:
        merchant = payment.get('merchant', '')
        category = categorize_merchant(merchant)
        payment['category'] = category
        if category == 'Other' and merchant:
            uncategorized_merchants.add(merchant)

    # If AI is enabled and we have uncategorized merchants, batch categorize
    if use_ai and ai_client and uncategorized_merchants:
        try:
            ai_categories = ai_client.categorize_merchants_batch(
                list(uncategorized_merchants)
            )
            # Update payments with AI categories
            for payment in payments:
                if payment['category'] == 'Other':
                    merchant = payment.get('merchant', '')
                    if merchant in ai_categories:
                        payment['category'] = ai_categories[merchant]
                        payment['category_source'] = 'ai'
        except Exception:
            pass

    return payments


def get_category_totals(payments: list) -> Dict[str, float]:
    """
    Calculate total spending by category.

    Args:
        payments: List of payment dicts

    Returns:
        Dict mapping category names to total amounts
    """
    totals = {}
    for payment in payments:
        if payment.get('status') == 'success':
            category = payment.get('category', 'Other')
            amount = payment.get('amount', 0)
            totals[category] = totals.get(category, 0) + amount
    return dict(sorted(totals.items(), key=lambda x: x[1], reverse=True))
