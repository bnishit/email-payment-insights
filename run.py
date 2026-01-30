#!/usr/bin/env python3
"""
Email Payment Insights - CLI Entry Point

Extract payment data from emails and generate an interactive dashboard.

Usage:
    python run.py your.mbox                    # Basic usage
    python run.py your.mbox --providers razorpay,hdfc
    python run.py your.mbox --cutoff-date 2024-01-01
    python run.py your.mbox --output ./my-report
    python run.py your.mbox --rules config/custom_rules.yaml
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path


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
        help='Path to mbox file (from Gmail Takeout)'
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

    args = parser.parse_args()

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
        from src.analyzer import compute_stats, get_date_range, generate_insights
        from src.dashboard import generate_dashboard
    except ImportError as e:
        print(f"Error importing modules: {e}")
        print("Make sure you're running from the email-payment-insights directory")
        sys.exit(1)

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
    print(f"{'='*60}\n")
    print(f"📂 Input: {mbox_path}")

    # Parse emails
    print("\n🔍 Parsing emails...")
    parser = PaymentParser(custom_rules=custom_rules, providers=providers)

    try:
        payments = parser.parse_mbox(str(mbox_path))
    except Exception as e:
        print(f"Error parsing mbox file: {e}")
        sys.exit(1)

    stats = parser.get_stats()
    print(f"   Scanned {stats['total_emails']:,} emails")
    print(f"   Found {stats['payments_found']:,} payment records")

    if args.verbose and stats['by_source']:
        print("\n   By source:")
        for source, count in sorted(stats['by_source'].items(), key=lambda x: -x[1]):
            print(f"     - {source}: {count}")

    if not payments:
        print("\n⚠️  No payment records found!")
        print("   Try checking if your mbox file contains payment notification emails")
        if providers:
            print(f"   Providers filtered: {', '.join(providers)}")
        sys.exit(0)

    # Categorize merchants
    print("\n📊 Categorizing merchants...")
    payments = categorize_payments(payments)

    # Compute statistics
    print("📈 Computing statistics...")
    analysis = compute_stats(payments, cutoff_date)
    date_range = get_date_range(payments)

    # Generate insights
    insights = generate_insights(analysis)
    print("\n💡 Key Insights:")
    for insight in insights:
        print(f"   • {insight}")

    # Generate dashboard
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    dashboard_path = output_dir / f'dashboard_{timestamp}.html'

    print(f"\n🎨 Generating dashboard...")
    generate_dashboard(payments, analysis, str(dashboard_path))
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
        with open(json_path, 'w') as f:
            json.dump({
                'payments': payments,
                'stats': analysis,
                'date_range': date_range,
                'generated_at': datetime.now().isoformat()
            }, f, indent=2, default=str)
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

    if cutoff_date and analysis.get('comparison'):
        comp = analysis['comparison']
        direction = "increased" if comp['total_change'] > 0 else "decreased"
        print(f"\n   📅 After {cutoff_date}:")
        print(f"      Daily spending {direction} by {abs(comp['daily_avg_change_pct']):.1f}%")

    print(f"\n✨ Open {latest_path} in your browser to view the dashboard!\n")


if __name__ == '__main__':
    main()
