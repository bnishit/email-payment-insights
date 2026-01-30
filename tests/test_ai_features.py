"""
Tests for AI-powered features in email-payment-insights.
"""

import sys
import os
import unittest
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.parser import PaymentParser
from src.categorizer import categorize_merchant, categorize_payments
from src.analyzer import compute_stats, generate_insights, generate_ai_insights
from src.ai_client import OpenRouterClient, create_ai_client
from src.ai_insights import generate_ai_insights as ai_gen_insights, InsightGenerator
from src.rule_builder import test_rule_against_samples


class TestParserWithAI(unittest.TestCase):
    """Test PaymentParser with AI integration."""

    def test_parser_init_without_ai(self):
        """Parser should work without AI client."""
        parser = PaymentParser()
        self.assertIsNone(parser.ai_client)
        self.assertEqual(parser.ai_features, [])
        self.assertTrue(parser.fallback_to_regex)

    def test_parser_init_with_ai_params(self):
        """Parser should accept AI parameters."""
        mock_client = Mock()
        parser = PaymentParser(
            ai_client=mock_client,
            ai_features=['extraction', 'categorization'],
            fallback_to_regex=False
        )
        self.assertEqual(parser.ai_client, mock_client)
        self.assertEqual(parser.ai_features, ['extraction', 'categorization'])
        self.assertFalse(parser.fallback_to_regex)

    def test_parser_stats_include_ai_metrics(self):
        """Parser stats should include AI extraction counts."""
        parser = PaymentParser()
        stats = parser.get_stats()
        self.assertIn('ai_extracted', stats)
        self.assertIn('regex_extracted', stats)
        self.assertEqual(stats['ai_extracted'], 0)
        self.assertEqual(stats['regex_extracted'], 0)


class TestCategorizerWithAI(unittest.TestCase):
    """Test categorizer with AI integration."""

    def test_categorize_merchant_without_ai(self):
        """Should categorize known merchants with regex."""
        self.assertEqual(categorize_merchant('Amazon'), 'Shopping')
        self.assertEqual(categorize_merchant('Swiggy'), 'Food & Dining')
        self.assertEqual(categorize_merchant('Uber'), 'Transport')
        self.assertEqual(categorize_merchant('Netflix'), 'Entertainment')

    def test_categorize_merchant_unknown_without_ai(self):
        """Unknown merchants should return 'Other' without AI."""
        self.assertEqual(categorize_merchant('RandomMerchant123'), 'Other')

    def test_categorize_merchant_with_ai_fallback(self):
        """Should use AI for unknown merchants when available."""
        mock_client = Mock()
        mock_client.categorize_merchant.return_value = 'Health & Fitness'

        # Use a merchant name that doesn't match any regex patterns
        result = categorize_merchant('XyzCorpServices', ai_client=mock_client)
        self.assertEqual(result, 'Health & Fitness')
        mock_client.categorize_merchant.assert_called_once_with('XyzCorpServices')

    def test_categorize_merchant_ai_returns_other(self):
        """Should return 'Other' if AI also returns 'Other'."""
        mock_client = Mock()
        mock_client.categorize_merchant.return_value = 'Other'

        result = categorize_merchant('UnknownThing', ai_client=mock_client)
        self.assertEqual(result, 'Other')

    def test_categorize_payments_batch(self):
        """Should batch categorize payments with AI."""
        mock_client = Mock()
        mock_client.categorize_merchants_batch.return_value = {
            'LocalGym': 'Health & Fitness',
            'CoffeeShop': 'Food & Dining'
        }

        payments = [
            {'merchant': 'Amazon', 'amount': 100, 'status': 'success'},
            {'merchant': 'LocalGym', 'amount': 50, 'status': 'success'},
            {'merchant': 'CoffeeShop', 'amount': 20, 'status': 'success'},
        ]

        result = categorize_payments(payments, ai_client=mock_client, use_ai=True)

        self.assertEqual(result[0]['category'], 'Shopping')  # Regex matched
        self.assertEqual(result[1]['category'], 'Health & Fitness')  # AI categorized
        self.assertEqual(result[2]['category'], 'Food & Dining')  # AI categorized


class TestAnalyzerWithAI(unittest.TestCase):
    """Test analyzer with AI insights."""

    def test_generate_insights_without_ai(self):
        """Should generate basic insights without AI."""
        stats = {
            'total_amount': 10000,
            'total_count': 50,
            'avg_amount': 200,
            'by_category': {'Shopping': {'total': 5000, 'count': 25}},
            'top_merchants': [{'merchant': 'Amazon', 'total': 3000, 'count': 15}],
            'failed_count': 2
        }

        insights = generate_insights(stats)

        self.assertTrue(len(insights) > 0)
        self.assertTrue(any('10,000' in i for i in insights))

    def test_generate_ai_insights_without_client(self):
        """Should return empty list when AI client is None."""
        result = generate_ai_insights([], {}, None)
        self.assertEqual(result, [])


class TestAIClient(unittest.TestCase):
    """Test OpenRouterClient."""

    def test_client_requires_api_key(self):
        """Should raise error without API key."""
        # Clear env var if set
        old_key = os.environ.pop('OPENROUTER_API_KEY', None)
        try:
            with self.assertRaises(ValueError):
                OpenRouterClient(api_key=None)
        finally:
            if old_key:
                os.environ['OPENROUTER_API_KEY'] = old_key

    def test_client_accepts_api_key(self):
        """Should accept API key parameter."""
        client = OpenRouterClient(api_key='test-key')
        self.assertEqual(client.api_key, 'test-key')
        self.assertEqual(client.model, 'anthropic/claude-3-haiku')

    def test_client_custom_model(self):
        """Should accept custom model."""
        client = OpenRouterClient(
            api_key='test-key',
            model='anthropic/claude-3.5-sonnet'
        )
        self.assertEqual(client.model, 'anthropic/claude-3.5-sonnet')

    def test_client_is_available(self):
        """Should report availability correctly."""
        client = OpenRouterClient(api_key='test-key')
        self.assertTrue(client.is_available())

    def test_create_ai_client_disabled(self):
        """Should return None when AI is disabled."""
        settings = {'ai': {'enabled': False}}
        client = create_ai_client(settings)
        self.assertIsNone(client)

    def test_create_ai_client_no_key(self):
        """Should return None when no API key."""
        old_key = os.environ.pop('OPENROUTER_API_KEY', None)
        try:
            settings = {'ai': {'enabled': True, 'api_key': ''}}
            client = create_ai_client(settings)
            self.assertIsNone(client)
        finally:
            if old_key:
                os.environ['OPENROUTER_API_KEY'] = old_key


class TestRuleBuilder(unittest.TestCase):
    """Test rule builder utilities."""

    def test_rule_against_samples(self):
        """Should test rule patterns against samples."""
        rule = {
            'test_bank': {
                'name': 'Test Bank',
                'subject_patterns': [r'₹\s*([\d,]+).*debited'],
                'amount_patterns': [r'₹\s*([\d,]+(?:\.\d{2})?)'],
            }
        }

        samples = [
            '₹1,000 debited from your account',
            '₹500.50 debited to Amazon',
            'Your order is confirmed',  # Should not match
        ]

        results = test_rule_against_samples(rule, samples)

        self.assertEqual(len(results), 3)
        self.assertTrue(results[0]['matched'])
        self.assertEqual(results[0]['amount'], 1000.0)
        self.assertTrue(results[1]['matched'])
        self.assertEqual(results[1]['amount'], 500.50)
        self.assertFalse(results[2]['matched'])


class TestInsightGenerator(unittest.TestCase):
    """Test InsightGenerator class."""

    def test_generator_without_ai(self):
        """Should work without AI client."""
        generator = InsightGenerator(ai_client=None)
        insights = generator.generate_all_insights([], {})
        self.assertEqual(insights, [])

    def test_generator_with_mock_ai(self):
        """Should use AI client for insights."""
        mock_client = Mock()
        mock_client.is_available.return_value = True
        mock_client.generate_insights.return_value = ['Test insight 1', 'Test insight 2']

        generator = InsightGenerator(ai_client=mock_client)

        # The generator calls the global function which uses the client
        with patch('src.ai_insights.generate_ai_insights') as mock_gen:
            mock_gen.return_value = ['Mocked insight']
            insights = generator.generate_all_insights([], {})
            self.assertEqual(insights, ['Mocked insight'])


class TestDashboardWithAI(unittest.TestCase):
    """Test dashboard generation with AI features."""

    def test_dashboard_generates_with_ai_insights(self):
        """Dashboard should include AI insights section."""
        from src.dashboard import generate_dashboard, _build_ai_insights_section

        insights = ['Insight 1', 'Insight 2', 'Insight 3']
        html = _build_ai_insights_section(insights)

        self.assertIn('AI-Powered Analysis', html)
        self.assertIn('Insight 1', html)
        self.assertIn('Insight 2', html)
        self.assertIn('Insight 3', html)

    def test_dashboard_empty_without_insights(self):
        """Should return empty string when no insights."""
        from src.dashboard import _build_ai_insights_section

        html = _build_ai_insights_section([])
        self.assertEqual(html, "")

        html = _build_ai_insights_section(None)
        self.assertEqual(html, "")


class TestSettingsLoading(unittest.TestCase):
    """Test settings file loading."""

    def test_settings_file_exists(self):
        """Settings file should exist with correct structure."""
        import yaml

        settings_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'config', 'settings.yaml'
        )

        self.assertTrue(os.path.exists(settings_path))

        with open(settings_path, 'r') as f:
            settings = yaml.safe_load(f)

        self.assertIn('ai', settings)
        self.assertIn('enabled', settings['ai'])
        self.assertIn('provider', settings['ai'])
        self.assertIn('model', settings['ai'])
        self.assertIn('features', settings['ai'])


class TestIntegration(unittest.TestCase):
    """Integration tests for the full pipeline."""

    def test_full_pipeline_without_ai(self):
        """Full pipeline should work without AI."""
        from src.categorizer import categorize_payments
        from src.analyzer import compute_stats, generate_insights

        # Sample payments
        payments = [
            {
                'source': 'HDFC Bank',
                'merchant': 'Amazon',
                'amount': 1500.0,
                'status': 'success',
                'date': '2024-01-15 10:30:00'
            },
            {
                'source': 'Razorpay',
                'merchant': 'Swiggy',
                'amount': 350.0,
                'status': 'success',
                'date': '2024-01-16 12:00:00'
            }
        ]

        # Categorize
        payments = categorize_payments(payments)
        self.assertEqual(payments[0]['category'], 'Shopping')
        self.assertEqual(payments[1]['category'], 'Food & Dining')

        # Compute stats
        stats = compute_stats(payments)
        self.assertEqual(stats['total_amount'], 1850.0)
        self.assertEqual(stats['total_count'], 2)

        # Generate insights
        insights = generate_insights(stats)
        self.assertTrue(len(insights) > 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
