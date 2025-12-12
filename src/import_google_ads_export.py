#!/usr/bin/env python3
"""
Google Ads Export Importer for Mysa

Parses CSV/TSV exports from Google Ads Editor and converts them to the JSON format
used by the bulk approval tool.

Usage:
    python import_google_ads_export.py --file export.csv -o mysa_account.json
"""

import csv
import json
import os
import re
import argparse
from typing import Optional
from datetime import datetime


class GoogleAdsImporter:
    """Imports Google Ads Editor CSV/TSV exports to JSON format"""

    def __init__(self):
        self.campaigns = {}  # Use dict to dedupe by name
        self.ad_groups = {}  # Use dict to dedupe by campaign+name
        self.rsa_ads = []
        self.rda_ads = []
        self.negative_keywords = []

    def _detect_encoding(self, filepath: str) -> str:
        """Detect file encoding by reading first bytes"""
        with open(filepath, 'rb') as f:
            first_bytes = f.read(4)
            if first_bytes.startswith(b'\xff\xfe'):
                return 'utf-16-le'
            if first_bytes.startswith(b'\xfe\xff'):
                return 'utf-16-be'
            if first_bytes.startswith(b'\xef\xbb\xbf'):
                return 'utf-8-sig'
            return 'utf-8-sig'

    def _clean_key(self, key: str) -> str:
        """Remove BOM and whitespace from column key"""
        return key.strip().lstrip('\ufeff')

    def _get_value(self, row: dict, *keys) -> str:
        """Get value from row, trying multiple possible column names"""
        for key in keys:
            # Try exact match (with potential BOM)
            for k, v in row.items():
                clean_k = self._clean_key(k)
                if clean_k.lower() == key.lower() and v:
                    return v.strip()
        return ''

    def import_file(self, filepath: str):
        """Import Google Ads Editor export file"""
        encoding = self._detect_encoding(filepath)

        with open(filepath, 'r', encoding=encoding) as f:
            first_line = f.readline()
            f.seek(0)
            delimiter = '\t' if '\t' in first_line else ','

            reader = csv.DictReader(f, delimiter=delimiter)

            for row in reader:
                self._process_row(row)

        print(f"Processed file: {filepath}")

    def _process_row(self, row: dict):
        """Process a single row from the export"""
        campaign = self._get_value(row, 'Campaign')
        ad_group = self._get_value(row, 'Ad Group')
        headline1 = self._get_value(row, 'Headline 1')
        campaign_status = self._get_value(row, 'Campaign Status')
        ad_group_status = self._get_value(row, 'Ad Group Status')

        # Campaign row: has campaign name and campaign status, no ad group
        if campaign and campaign_status and not ad_group:
            self._add_campaign(row, campaign)

        # Ad group row: has campaign, ad group, and ad group status, no headline
        elif campaign and ad_group and ad_group_status and not headline1:
            self._add_ad_group(row, campaign, ad_group)

        # RSA row: has headlines
        elif headline1 and campaign and ad_group:
            self._add_rsa(row, campaign, ad_group)

    def _add_campaign(self, row: dict, name: str):
        """Add or update a campaign"""
        if name in self.campaigns:
            return  # Already have this campaign

        campaign = {
            'name': name,
            'action': 'Edit',
            'status': self._get_value(row, 'Campaign Status') or 'Enabled',
            'campaign_type': self._get_value(row, 'Campaign Type') or 'Search',
        }

        budget = self._get_value(row, 'Budget')
        if budget:
            budget = re.sub(r'[^\d.]', '', budget)
            if budget:
                campaign['budget'] = budget

        bid_strategy = self._get_value(row, 'Bid Strategy Type')
        if bid_strategy:
            campaign['bid_strategy_type'] = bid_strategy

        networks = self._get_value(row, 'Networks')
        if networks:
            campaign['networks'] = networks

        start_date = self._get_value(row, 'Start Date')
        if start_date:
            campaign['start_date'] = self._normalize_date(start_date)

        end_date = self._get_value(row, 'End Date')
        if end_date:
            campaign['end_date'] = self._normalize_date(end_date)

        self.campaigns[name] = campaign

    def _add_ad_group(self, row: dict, campaign: str, name: str):
        """Add or update an ad group"""
        key = f"{campaign}|{name}"
        if key in self.ad_groups:
            return  # Already have this ad group

        ad_group = {
            'name': name,
            'campaign': campaign,
            'action': 'Edit',
            'status': self._get_value(row, 'Ad Group Status') or 'Enabled',
            'ad_group_type': self._get_value(row, 'Ad Group Type') or 'Standard',
        }

        cpc = self._get_value(row, 'Max CPC')
        if cpc:
            cpc = re.sub(r'[^\d.]', '', cpc)
            if cpc:
                ad_group['default_max_cpc'] = cpc

        self.ad_groups[key] = ad_group

    def _add_rsa(self, row: dict, campaign: str, ad_group: str):
        """Add a responsive search ad"""
        # Collect headlines
        headlines = []
        headline_positions = []
        for i in range(1, 16):
            headline = self._get_value(row, f'Headline {i}')
            if headline:
                headlines.append(headline)
                pos = self._get_value(row, f'Headline {i} position')
                headline_positions.append(int(pos) if pos and pos.isdigit() else None)

        if not headlines:
            return

        # Collect descriptions
        descriptions = []
        description_positions = []
        for i in range(1, 5):
            desc = self._get_value(row, f'Description {i}')
            if desc:
                descriptions.append(desc)
                pos = self._get_value(row, f'Description {i} position')
                description_positions.append(int(pos) if pos and pos.isdigit() else None)

        rsa = {
            'campaign': campaign,
            'ad_group': ad_group,
            'action': 'Edit',
            'status': self._get_value(row, 'Status') or 'Enabled',
            'headlines': headlines,
            'descriptions': descriptions,
        }

        # Add positions if any are set
        if any(p is not None for p in headline_positions):
            rsa['headline_positions'] = headline_positions
        if any(p is not None for p in description_positions):
            rsa['description_positions'] = description_positions

        final_url = self._get_value(row, 'Final URL')
        if final_url:
            rsa['final_url'] = final_url.split(';')[0].strip()

        path1 = self._get_value(row, 'Path 1')
        if path1:
            rsa['path1'] = path1

        path2 = self._get_value(row, 'Path 2')
        if path2:
            rsa['path2'] = path2

        # Check for duplicates
        for existing in self.rsa_ads:
            if (existing['campaign'] == campaign and
                existing['ad_group'] == ad_group and
                existing['headlines'] == headlines):
                return  # Duplicate

        self.rsa_ads.append(rsa)

    def _normalize_date(self, date_str: str) -> str:
        """Normalize date to YYYY-MM-DD format"""
        if not date_str:
            return ''

        if re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
            return date_str

        for fmt in ['%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d', '%m-%d-%Y', '%b %d, %Y']:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime('%Y-%m-%d')
            except ValueError:
                continue

        return date_str

    def to_json(self) -> dict:
        """Export to JSON format"""
        result = {}

        if self.campaigns:
            result['campaigns'] = list(self.campaigns.values())
        if self.ad_groups:
            result['ad_groups'] = list(self.ad_groups.values())
        if self.rsa_ads:
            result['responsive_search_ads'] = self.rsa_ads
        if self.rda_ads:
            result['responsive_display_ads'] = self.rda_ads
        if self.negative_keywords:
            result['negative_keywords'] = self.negative_keywords

        return result

    def save_json(self, filepath: str):
        """Save to JSON file"""
        with open(filepath, 'w') as f:
            json.dump(self.to_json(), f, indent=2)

    def summary(self) -> str:
        """Return summary of imported data"""
        lines = ["Import Summary:"]
        lines.append(f"  Campaigns: {len(self.campaigns)}")
        lines.append(f"  Ad Groups: {len(self.ad_groups)}")
        lines.append(f"  RSA Ads: {len(self.rsa_ads)}")
        lines.append(f"  RDA Ads: {len(self.rda_ads)}")
        lines.append(f"  Negative Keywords: {len(self.negative_keywords)}")
        return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Import Google Ads Editor export to JSON format for Mysa",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python import_google_ads_export.py --file export.csv -o mysa_account.json
"""
    )

    parser.add_argument('--file', '-f', required=True, help='Google Ads Editor export file')
    parser.add_argument('--output', '-o', default='mysa_google_ads.json',
                        help='Output JSON file (default: mysa_google_ads.json)')

    args = parser.parse_args()

    importer = GoogleAdsImporter()
    importer.import_file(args.file)

    data = importer.to_json()
    if not data:
        print("No data imported.")
        return

    importer.save_json(args.output)
    print(f"\n{importer.summary()}")
    print(f"\nSaved to: {args.output}")
    print(f"\nYou can now load this file in the bulk approval UI!")


if __name__ == '__main__':
    main()
