#!/usr/bin/env python3
"""
Email Payment Insights - CLI Entry Point

Extract payment data from emails and generate an interactive dashboard.
Supports optional AI-powered extraction and insights via OpenRouter.

Usage:
    python run.py your.mbox                    # Basic usage
    python run.py your.mbox --providers razorpay,hdfc
    python run.py your.mbox --cutoff-date 2024-01-01
    python run.py your.mbox --output ./my-report
    python run.py your.mbox --rules config/custom_rules.yaml

AI-Enhanced Usage:
    python run.py your.mbox --ai-enabled --ai-key sk-or-v1-xxx
    python run.py your.mbox --settings config/settings.yaml
    python run.py your.mbox --ai-enabled --ai-features insights
    python run.py --build-rule                 # Interactive rule builder
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path


def load_settings(settings_path: str) -> dict:
    """Load settings from YAML file."""
    try:
        import yaml
        with open(settings_path, 'r') as f:
            return yaml.safe_load(f) or {}
    except ImportError:
        print("Warning: PyYAML required for settings file. Install with: pip install pyyaml")
        return {}
    except Exception as e:
        print(f"Warning: Failed to load settings: {e}")
        return {}


def main():
    parser = argparse.ArgumentParser(
        description='Extract payment insights from email notifications',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s mail.mbox                          Parse all payment emails
  %(prog)s mail.mbox --providers razorpay     Only parse Razorpay emails
  %(prog)s mail.mbox --cutoff-date 2024-06-01 Compare before/after date
  %(prog)s mail.mbox --output ./reports       Custom output directory
  %(prog)s mail.mbox --rules my_rules.yaml    Use custom parsing rules

AI-Enhanced:
  %(prog)s mail.mbox --ai-enabled --ai-key YOUR_KEY
  %(prog)s mail.mbox --settings config/settings.yaml
  %(prog)s mail.mbox --ai-enabled --ai-features insights
  %(prog)s --build-rule                       Interactive rule builder

Supported payment sources:
  - Razorpay
  - HDFC Bank, ICICI Bank, SBI, Axis Bank, Kotak Bank
  - PhonePe, Paytm, Google Pay
  - Amazon, Flipkart, Swiggy, Zomato, Uber, Ola
  - Generic (any email with ₹/Rs./INR amounts)
'''
    )

    parser.add_argument(
        'mbox_path',
        nargs='?',
        help='Path to mbox file (from Gmail Takeout)'
    )

    # Rule builder mode
    parser.add_argument(
        '--build-rule',
        help='Launch interactive rule builder',
        action='store_true'
    )

    parser.add_argument(
        '--providers',
        help='Comma-separated list of providers to parse (e.g., razorpay,hdfc,icici)',
        default=None
    )

    parser.add_argument(
        '--cutoff-date',
        help='Compare spending before/after this date (YYYY-MM-DD format)',
        default=None
    )

    parser.add_argument(
        '--output', '-o',
        help='Output directory for dashboard (default: ./output)',
        default='./output'
    )

    parser.add_argument(
        '--rules',
        help='Path to custom rules YAML file',
        default=None
    )

    parser.add_argument(
        '--json',
        help='Also export data as JSON',
        action='store_true'
    )

    parser.add_argument(
        '--verbose', '-v',
        help='Show detailed parsing progress',
        action='store_true'
    )

    # AI configuration
    parser.add_argument(
        '--ai-enabled',
        help='Enable AI-powered features',
        action='store_true'
    )

    parser.add_argument(
        '--ai-key',
        help='OpenRouter API key (or set OPENROUTER_API_KEY env var)',
        default=None
    )

    parser.add_argument(
        '--ai-model',
        help='AI model to use (default: anthropic/claude-3-haiku)',
        default='anthropic/claude-3-haiku'
    )

    parser.add_argument(
        '--ai-features',
        help='Comma-separated AI features: extraction,categorization,insights',
        default='extraction,categorization,insights'
    )

    parser.add_argument(
        '--settings',
        help='Path to settings YAML file',
        default=None
    )

    args = parser.parse_args()

    # Handle rule builder mode
    if args.build_rule:
        ai_client = None
        if args.ai_enabled or args.ai_key:
            try:
                from src.ai_client import OpenRouterClient
                api_key = args.ai_key or os.environ.get('OPENROUTER_API_KEY')
                if api_key:
                    ai_client = OpenRouterClient(api_key=api_key, model=args.ai_model)
            except Exception as e:
                print(f"Note: AI assistance not available: {e}")

        from src.rule_builder import run_rule_builder
        run_rule_builder(ai_client=ai_client)
        sys.exit(0)

    # Require mbox_path for normal operation
    if not args.mbox_path:
        parser.error("mbox_path is required unless using --build-rule")

    # Validate mbox path
    mbox_path = Path(args.mbox_path)
    if not mbox_path.exists():
        print(f"Error: File not found: {mbox_path}")
        sys.exit(1)

    # Validate cutoff date if provided
    cutoff_date = None
    if args.cutoff_date:
        try:
            datetime.strptime(args.cutoff_date, '%Y-%m-%d')
            cutoff_date = args.cutoff_date
        except ValueError:
            print(f"Error: Invalid date format: {args.cutoff_date}")
            print("Use YYYY-MM-DD format (e.g., 2024-01-15)")
            sys.exit(1)

    # Parse providers
    providers = None
    if args.providers:
        providers = [p.strip().lower() for p in args.providers.split(',')]

    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Import our modules
    try:
        from src.parser import PaymentParser, load_custom_rules
        from src.categorizer import categorize_payments
        from src.analyzer import compute_stats, get_date_range, generate_insights, generate_ai_insights
        from src.dashboard import generate_dashboard
    except ImportError as e:
        print(f"Error importing modules: {e}")
        print("Make sure you're running from the email-payment-insights directory")
        sys.exit(1)

    # Load settings file if provided
    settings = {}
    if args.settings:
        settings_path = Path(args.settings)
        if settings_path.exists():
            settings = load_settings(str(settings_path))
            if args.verbose:
                print(f"Loaded settings from {settings_path}")

    # Configure AI client
    ai_client = None
    ai_features = []
    use_ai = args.ai_enabled or settings.get('ai', {}).get('enabled', False)

    if use_ai:
        try:
            from src.ai_client import create_ai_client, OpenRouterClient

            # Get API key from args, env, or settings
            api_key = (
                args.ai_key or
                os.environ.get('OPENROUTER_API_KEY') or
                settings.get('ai', {}).get('api_key')
            )

            if api_key:
                model = args.ai_model or settings.get('ai', {}).get('model', 'anthropic/claude-3-haiku')
                ai_client = OpenRouterClient(
                    api_key=api_key,
                    model=model,
                    timeout=settings.get('ai', {}).get('timeout', 30),
                    max_retries=settings.get('ai', {}).get('max_retries', 2)
                )

                # Parse AI features
                if args.ai_features:
                    ai_features = [f.strip() for f in args.ai_features.split(',')]
                else:
                    ai_settings = settings.get('ai', {}).get('features', {})
                    if ai_settings.get('extraction', True):
                        ai_features.append('extraction')
                    if ai_settings.get('categorization', True):
                        ai_features.append('categorization')
                    if ai_settings.get('insights', True):
                        ai_features.append('insights')

                if args.verbose:
                    print(f"   AI enabled: {model}")
                    print(f"   AI features: {', '.join(ai_features)}")
            else:
                print("Warning: AI enabled but no API key provided")
                print("   Set via --ai-key, OPENROUTER_API_KEY env var, or settings file")
        except ImportError as e:
            print(f"Warning: AI features not available: {e}")
        except Exception as e:
            print(f"Warning: Failed to initialize AI client: {e}")

    # Load custom rules if provided
    custom_rules = None
    if args.rules:
        rules_path = Path(args.rules)
        if not rules_path.exists():
            print(f"Warning: Custom rules file not found: {rules_path}")
        else:
            try:
                custom_rules = load_custom_rules(str(rules_path))
                if args.verbose:
                    print(f"Loaded {len(custom_rules)} custom rules")
            except Exception as e:
                print(f"Warning: Failed to load custom rules: {e}")

    print(f"\n{'='*60}")
    print("📧 Email Payment Insights")
    if ai_client:
        print("   🤖 AI-Enhanced Mode")
    print(f"{'='*60}\n")
    print(f"📂 Input: {mbox_path}")

    # Parse emails
    print("\n🔍 Parsing emails...")
    fallback_to_regex = settings.get('ai', {}).get('fallback_to_regex', True)
    parser_instance = PaymentParser(
        custom_rules=custom_rules,
        providers=providers,
        ai_client=ai_client if 'extraction' in ai_features else None,
        ai_features=ai_features,
        fallback_to_regex=fallback_to_regex
    )

    try:
        payments = parser_instance.parse_mbox(str(mbox_path))
    except Exception as e:
        print(f"Error parsing mbox file: {e}")
        sys.exit(1)

    stats = parser_instance.get_stats()
    print(f"   Scanned {stats['total_emails']:,} emails")
    print(f"   Found {stats['payments_found']:,} payment records")

    if args.verbose:
        if stats['by_source']:
            print("\n   By source:")
            for source, count in sorted(stats['by_source'].items(), key=lambda x: -x[1]):
                print(f"     - {source}: {count}")
        if ai_client and 'extraction' in ai_features:
            print(f"\n   AI extracted: {stats.get('ai_extracted', 0)}")
            print(f"   Regex extracted: {stats.get('regex_extracted', 0)}")

    if not payments:
        print("\n⚠️  No payment records found!")
        print("   Try checking if your mbox file contains payment notification emails")
        if providers:
            print(f"   Providers filtered: {', '.join(providers)}")
        sys.exit(0)

    # Categorize merchants
    print("\n📊 Categorizing merchants...")
    use_ai_categorization = ai_client and 'categorization' in ai_features
    payments = categorize_payments(
        payments,
        ai_client=ai_client if use_ai_categorization else None,
        use_ai=use_ai_categorization
    )

    # Compute statistics
    print("📈 Computing statistics...")
    analysis = compute_stats(payments, cutoff_date)
    date_range = get_date_range(payments)

    # Generate insights
    insights = generate_insights(analysis)
    print("\n💡 Key Insights:")
    for insight in insights:
        print(f"   • {insight}")

    # Generate AI insights if enabled
    ai_insights = []
    if ai_client and 'insights' in ai_features:
        print("\n🤖 Generating AI insights...")
        ai_insights = generate_ai_insights(payments, analysis, ai_client)
        if ai_insights:
            print("\n🧠 AI Analysis:")
            for insight in ai_insights[:5]:  # Show top 5 in console
                print(f"   • {insight}")
            if len(ai_insights) > 5:
                print(f"   ... and {len(ai_insights) - 5} more in dashboard")

    # Generate dashboard
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    dashboard_path = output_dir / f'dashboard_{timestamp}.html'

    print(f"\n🎨 Generating dashboard...")
    show_ai_badge = settings.get('display', {}).get('show_ai_badge', bool(ai_client))
    generate_dashboard(
        payments,
        analysis,
        str(dashboard_path),
        ai_insights=ai_insights,
        show_ai_badge=show_ai_badge
    )
    print(f"   ✅ Saved to: {dashboard_path}")

    # Create a latest symlink/copy
    latest_path = output_dir / 'dashboard.html'
    try:
        if latest_path.exists():
            latest_path.unlink()
        # Use copy instead of symlink for better compatibility
        import shutil
        shutil.copy(dashboard_path, latest_path)
        print(f"   📎 Also available at: {latest_path}")
    except Exception:
        pass

    # Export JSON if requested
    if args.json:
        import json
        json_path = output_dir / f'payments_{timestamp}.json'
        export_data = {
            'payments': payments,
            'stats': analysis,
            'date_range': date_range,
            'generated_at': datetime.now().isoformat()
        }
        if ai_insights:
            export_data['ai_insights'] = ai_insights
        with open(json_path, 'w') as f:
            json.dump(export_data, f, indent=2, default=str)
        print(f"   📄 JSON export: {json_path}")

    # Print summary
    print(f"\n{'='*60}")
    print("📋 Summary")
    print(f"{'='*60}")
    print(f"   Date range: {date_range['start']} to {date_range['end']}")
    print(f"   Total spending: ₹{analysis['total_amount']:,.2f}")
    print(f"   Transactions: {analysis['total_count']}")
    print(f"   Payment sources: {len(analysis['by_source'])}")
    print(f"   Categories: {len(analysis['by_category'])}")

    if ai_client:
        print(f"\n   🤖 AI Features: {', '.join(ai_features)}")
        if ai_insights:
            print(f"   🧠 AI Insights: {len(ai_insights)}")

    if cutoff_date and analysis.get('comparison'):
        comp = analysis['comparison']
        direction = "increased" if comp['total_change'] > 0 else "decreased"
        print(f"\n   📅 After {cutoff_date}:")
        print(f"      Daily spending {direction} by {abs(comp['daily_avg_change_pct']):.1f}%")

    print(f"\n✨ Open {latest_path} in your browser to view the dashboard!\n")


if __name__ == '__main__':
    main()
