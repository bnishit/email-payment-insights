"""
OpenRouter AI client for payment extraction and insights.

Provides AI-powered extraction, categorization, and insight generation
using OpenRouter's API with various model options.
"""

import json
import os
import re
from typing import Dict, List, Optional, Any

try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


class OpenRouterClient:
    """
    Client for OpenRouter API supporting payment extraction and analysis.

    Provides methods for:
    - Extracting payment details from email content
    - Categorizing merchants into spending categories
    - Generating natural language insights
    - Suggesting parsing rules from sample emails
    """

    BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

    # Available categories for consistent categorization
    CATEGORIES = [
        'Food & Dining', 'Shopping', 'Transport', 'Entertainment',
        'Bills & Utilities', 'Health & Fitness', 'Education',
        'Insurance', 'Investment', 'Subscription', 'Rent & Housing',
        'Travel & Vacation', 'Personal Care', 'Donation & Charity',
        'Government', 'Other'
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "anthropic/claude-3-haiku",
        timeout: int = 30,
        max_retries: int = 2,
        max_tokens: int = 500
    ):
        """
        Initialize OpenRouter client.

        Args:
            api_key: OpenRouter API key (or uses OPENROUTER_API_KEY env var)
            model: Model identifier (e.g., 'anthropic/claude-3-haiku')
            timeout: Request timeout in seconds
            max_retries: Number of retries for failed requests
            max_tokens: Maximum response tokens
        """
        if not HAS_REQUESTS:
            raise ImportError(
                "requests library is required for AI features. "
                "Install with: pip install requests"
            )

        self.api_key = api_key or os.environ.get('OPENROUTER_API_KEY')
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key required. "
                "Set via api_key parameter or OPENROUTER_API_KEY environment variable."
            )

        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.max_tokens = max_tokens

    def _make_request(
        self,
        messages: List[Dict],
        max_tokens: Optional[int] = None,
        json_output: bool = False
    ) -> Optional[str]:
        """
        Make a request to OpenRouter API.

        Args:
            messages: List of message dicts with 'role' and 'content'
            max_tokens: Override default max_tokens
            json_output: Request JSON formatted response

        Returns:
            Response content string or None on failure
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/email-payment-insights",
            "X-Title": "Email Payment Insights"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens or self.max_tokens,
        }

        if json_output:
            payload["response_format"] = {"type": "json_object"}

        for attempt in range(self.max_retries + 1):
            try:
                response = requests.post(
                    self.BASE_URL,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                data = response.json()
                return data['choices'][0]['message']['content']
            except requests.exceptions.Timeout:
                if attempt == self.max_retries:
                    return None
            except requests.exceptions.RequestException as e:
                if attempt == self.max_retries:
                    return None
            except (KeyError, IndexError):
                return None

        return None

    def extract_payment(
        self,
        subject: str,
        body: str,
        from_addr: str
    ) -> Optional[Dict[str, Any]]:
        """
        Extract payment details from email using AI.

        Args:
            subject: Email subject
            body: Email body (plain text)
            from_addr: Sender email address

        Returns:
            Dict with keys:
                - amount: float (payment amount)
                - merchant: str (merchant/payee name)
                - status: str ('success' or 'failed')
                - confidence: float (0-1 confidence score)
            Returns None if extraction fails
        """
        prompt = f"""Extract payment information from this email.

From: {from_addr}
Subject: {subject}
Body:
{body[:2000]}

Return a JSON object with these fields:
- amount: number (the payment amount in INR, without currency symbol)
- merchant: string (the merchant, payee, or recipient name)
- status: string ("success" or "failed")
- confidence: number (0.0 to 1.0, your confidence in the extraction)

If this is not a payment email or you cannot extract the information, return:
{{"amount": null, "merchant": null, "status": null, "confidence": 0}}

Return ONLY the JSON object, no other text."""

        response = self._make_request(
            [{"role": "user", "content": prompt}],
            json_output=True
        )

        if not response:
            return None

        try:
            data = json.loads(response)
            if data.get('amount') is not None and data.get('confidence', 0) > 0.3:
                return {
                    'amount': float(data['amount']),
                    'merchant': str(data.get('merchant', 'Unknown')),
                    'status': data.get('status', 'success'),
                    'confidence': float(data.get('confidence', 0.5))
                }
        except (json.JSONDecodeError, ValueError, TypeError):
            pass

        return None

    def categorize_merchant(self, merchant: str) -> Optional[str]:
        """
        Categorize a merchant using AI.

        Args:
            merchant: Merchant name to categorize

        Returns:
            Category name string or None if categorization fails
        """
        categories_str = ', '.join(self.CATEGORIES)

        prompt = f"""Categorize this merchant into one of these spending categories:
{categories_str}

Merchant: {merchant}

Return ONLY the category name, nothing else."""

        response = self._make_request(
            [{"role": "user", "content": prompt}],
            max_tokens=50
        )

        if response:
            category = response.strip().strip('"\'')
            # Verify it's a valid category
            for valid_cat in self.CATEGORIES:
                if category.lower() == valid_cat.lower():
                    return valid_cat
            # Try partial match
            for valid_cat in self.CATEGORIES:
                if valid_cat.lower() in category.lower():
                    return valid_cat

        return None

    def categorize_merchants_batch(
        self,
        merchants: List[str]
    ) -> Dict[str, str]:
        """
        Categorize multiple merchants in a single API call.

        Args:
            merchants: List of merchant names

        Returns:
            Dict mapping merchant names to categories
        """
        if not merchants:
            return {}

        # Limit batch size
        merchants = merchants[:50]
        categories_str = ', '.join(self.CATEGORIES)
        merchants_list = '\n'.join(f"- {m}" for m in merchants)

        prompt = f"""Categorize each merchant into one of these categories:
{categories_str}

Merchants:
{merchants_list}

Return a JSON object mapping each merchant name to its category.
Example: {{"Amazon": "Shopping", "Swiggy": "Food & Dining"}}

Return ONLY the JSON object."""

        response = self._make_request(
            [{"role": "user", "content": prompt}],
            max_tokens=len(merchants) * 50,
            json_output=True
        )

        if not response:
            return {}

        try:
            data = json.loads(response)
            # Validate categories
            result = {}
            for merchant, category in data.items():
                for valid_cat in self.CATEGORIES:
                    if category.lower() == valid_cat.lower():
                        result[merchant] = valid_cat
                        break
                else:
                    result[merchant] = 'Other'
            return result
        except json.JSONDecodeError:
            return {}

    def generate_insights(
        self,
        payments: List[Dict],
        stats: Dict[str, Any],
        max_tokens: int = 1000
    ) -> List[str]:
        """
        Generate natural language insights from payment data.

        Args:
            payments: List of payment dicts
            stats: Statistics dict from analyzer
            max_tokens: Max response tokens

        Returns:
            List of insight strings
        """
        # Prepare summary data
        total = stats.get('total_amount', 0)
        count = stats.get('total_count', 0)
        by_category = stats.get('by_category', {})
        by_month = stats.get('by_month', {})
        top_merchants = stats.get('top_merchants', [])[:10]
        comparison = stats.get('comparison')

        # Format category data
        cat_summary = '\n'.join(
            f"  - {cat}: ₹{data['total']:,.2f} ({data['count']} transactions)"
            for cat, data in list(by_category.items())[:8]
        )

        # Format merchant data
        merchant_summary = '\n'.join(
            f"  - {m['merchant']}: ₹{m['total']:,.2f} ({m['count']} txns)"
            for m in top_merchants[:5]
        )

        # Format monthly data
        month_summary = '\n'.join(
            f"  - {month}: ₹{data['total']:,.2f}"
            for month, data in list(by_month.items())[-6:]
        )

        prompt = f"""Analyze this spending data and provide 6-8 actionable insights.

SPENDING SUMMARY:
Total: ₹{total:,.2f} across {count} transactions

TOP CATEGORIES:
{cat_summary}

TOP MERCHANTS:
{merchant_summary}

MONTHLY TREND (recent):
{month_summary}
"""

        if comparison:
            prompt += f"""
DATE COMPARISON (cutoff: {comparison['cutoff_date']}):
  Before: ₹{comparison['before']['total']:,.2f} ({comparison['before']['count']} txns)
  After: ₹{comparison['after']['total']:,.2f} ({comparison['after']['count']} txns)
  Daily avg change: {comparison['daily_avg_change_pct']:+.1f}%
"""

        prompt += """
Provide insights about:
1. Spending patterns and trends
2. Category breakdown analysis
3. Notable observations about top merchants
4. Budget optimization suggestions
5. Any unusual or concerning patterns

Return a JSON array of insight strings. Each insight should be 1-2 sentences, actionable and specific.
Example: ["Your food spending of ₹X represents Y% of total - consider meal planning to reduce this.", ...]

Return ONLY the JSON array."""

        response = self._make_request(
            [{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            json_output=True
        )

        if not response:
            return []

        try:
            insights = json.loads(response)
            if isinstance(insights, list):
                return [str(i) for i in insights if i]
        except json.JSONDecodeError:
            # Try to extract insights from non-JSON response
            lines = response.strip().split('\n')
            insights = []
            for line in lines:
                line = line.strip().lstrip('0123456789.-) ')
                if line and len(line) > 20:
                    insights.append(line)
            return insights[:8]

        return []

    def suggest_rule(
        self,
        sample_emails: List[Dict[str, str]]
    ) -> Optional[Dict[str, Any]]:
        """
        Generate a parsing rule configuration from sample emails.

        Args:
            sample_emails: List of dicts with 'subject', 'from', 'body' keys

        Returns:
            Rule dict ready for YAML configuration, or None on failure
        """
        if not sample_emails:
            return None

        samples_text = '\n\n'.join(
            f"Sample {i+1}:\nFrom: {s.get('from', '')}\nSubject: {s.get('subject', '')}\nBody excerpt: {s.get('body', '')[:500]}"
            for i, s in enumerate(sample_emails[:5])
        )

        prompt = f"""Analyze these payment notification emails and create a parsing rule configuration.

{samples_text}

Create a rule configuration with:
1. name: Display name for this payment source
2. sender_patterns: List of email domain patterns to match
3. subject_patterns: Regex patterns to identify these emails
4. amount_patterns: Regex patterns to extract the amount (use capture group)
5. amount_source: 'subject', 'body', or 'html'
6. merchant_from: 'subject', 'body', 'sender', or 'fixed'
7. merchant_patterns: Regex patterns to extract merchant name (if applicable)
8. merchant_value: Fixed merchant name (if merchant_from is 'fixed')
9. status: 'success' or status_patterns dict

Return a JSON object with the rule configuration.
Example:
{{
  "name": "My Bank",
  "sender_patterns": ["mybank.com"],
  "subject_patterns": ["Transaction Alert.*₹([\\\\d,]+)"],
  "amount_patterns": ["₹\\\\s*([\\\\d,]+(?:\\\\.\\\\d{{2}})?)", "Rs\\\\.?\\\\s*([\\\\d,]+)"],
  "amount_source": "subject",
  "merchant_from": "body",
  "merchant_patterns": ["(?:to|at)\\\\s+([A-Za-z0-9][A-Za-z0-9\\\\s&\\\\-\\\\.]+)"],
  "status": "success",
  "priority": 2
}}

Return ONLY the JSON object."""

        response = self._make_request(
            [{"role": "user", "content": prompt}],
            max_tokens=800,
            json_output=True
        )

        if not response:
            return None

        try:
            rule = json.loads(response)
            # Validate required fields
            if 'name' in rule and 'subject_patterns' in rule:
                # Ensure lists
                for key in ['sender_patterns', 'subject_patterns', 'amount_patterns', 'merchant_patterns']:
                    if key in rule and not isinstance(rule[key], list):
                        rule[key] = [rule[key]]
                return rule
        except json.JSONDecodeError:
            pass

        return None

    def is_available(self) -> bool:
        """Check if the AI client is properly configured and available."""
        return bool(self.api_key and HAS_REQUESTS)


def create_ai_client(settings: Dict[str, Any]) -> Optional[OpenRouterClient]:
    """
    Factory function to create an AI client from settings.

    Args:
        settings: Settings dict with 'ai' section

    Returns:
        Configured OpenRouterClient or None if AI is disabled
    """
    ai_settings = settings.get('ai', {})

    if not ai_settings.get('enabled', False):
        return None

    api_key = ai_settings.get('api_key') or os.environ.get('OPENROUTER_API_KEY')
    if not api_key:
        return None

    try:
        return OpenRouterClient(
            api_key=api_key,
            model=ai_settings.get('model', 'anthropic/claude-3-haiku'),
            timeout=ai_settings.get('timeout', 30),
            max_retries=ai_settings.get('max_retries', 2),
            max_tokens=ai_settings.get('max_tokens', 500)
        )
    except (ValueError, ImportError):
        return None
