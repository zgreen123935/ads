#!/usr/bin/env python3
"""
Google Ads Bulk Approval Server

Serves the approval UI and handles CSV generation for approved changes.

Usage:
    python bulk_approval_server.py [--port PORT]

Then open http://localhost:8080 in your browser.
"""

import http.server
import socketserver
import json
import os
import io
import zipfile
from urllib.parse import parse_qs, urlparse
from datetime import datetime

# Import the generator
from google_ads_bulk_generator import (
    GoogleAdsBulkGenerator,
    Campaign,
    AdGroup,
    ResponsiveSearchAd,
    ResponsiveDisplayAd,
    NegativeKeyword
)

PORT = 8080
DIRECTORY = os.path.dirname(os.path.abspath(__file__))


class BulkApprovalHandler(http.server.SimpleHTTPRequestHandler):
    """Custom handler for the bulk approval server"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_GET(self):
        """Handle GET requests"""
        parsed = urlparse(self.path)

        if parsed.path == '/' or parsed.path == '':
            # Serve the main HTML file
            self.path = '/bulk_approval_ui.html'
            return super().do_GET()

        return super().do_GET()

    def do_POST(self):
        """Handle POST requests"""
        parsed = urlparse(self.path)

        if parsed.path == '/api/generate-csv':
            self.handle_generate_csv()
        elif parsed.path == '/api/validate':
            self.handle_validate()
        else:
            self.send_error(404, "Not Found")

    def handle_generate_csv(self):
        """Generate CSV files from approved changes and return as ZIP"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data.decode('utf-8'))
        except json.JSONDecodeError as e:
            self.send_error(400, f"Invalid JSON: {e}")
            return

        # Create generator
        generator = GoogleAdsBulkGenerator(output_dir=".", validate=False)

        # Load the approved changes
        for c in data.get("campaigns", []):
            generator.add_campaign(Campaign(**c))

        for ag in data.get("ad_groups", []):
            generator.add_ad_group(AdGroup(**ag))

        for rsa in data.get("responsive_search_ads", []):
            generator.add_responsive_search_ad(ResponsiveSearchAd(**rsa))

        for rda in data.get("responsive_display_ads", []):
            generator.add_responsive_display_ad(ResponsiveDisplayAd(**rda))

        for nk in data.get("negative_keywords", []):
            generator.add_negative_keyword(NegativeKeyword(**nk))

        # Generate CSVs in memory
        zip_buffer = io.BytesIO()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Generate each CSV type if there's data
            if generator.campaigns:
                csv_content = self._generate_csv_content(generator, 'campaigns')
                zf.writestr(f"approved_{timestamp}_campaigns.csv", csv_content)

            if generator.ad_groups:
                csv_content = self._generate_csv_content(generator, 'ad_groups')
                zf.writestr(f"approved_{timestamp}_ad_groups.csv", csv_content)

            if generator.rsa_ads:
                csv_content = self._generate_csv_content(generator, 'rsa')
                zf.writestr(f"approved_{timestamp}_responsive_search_ads.csv", csv_content)

            if generator.rda_ads:
                csv_content = self._generate_csv_content(generator, 'rda')
                zf.writestr(f"approved_{timestamp}_responsive_display_ads.csv", csv_content)

            if generator.negative_keywords:
                csv_content = self._generate_csv_content(generator, 'negative_keywords')
                zf.writestr(f"approved_{timestamp}_negative_keywords.csv", csv_content)

            # Also include the JSON for reference
            zf.writestr(f"approved_{timestamp}_instructions.json", json.dumps(data, indent=2))

        zip_buffer.seek(0)
        zip_data = zip_buffer.getvalue()

        # Send response
        self.send_response(200)
        self.send_header('Content-Type', 'application/zip')
        self.send_header('Content-Disposition', f'attachment; filename="approved_bulk_upload_{timestamp}.zip"')
        self.send_header('Content-Length', len(zip_data))
        self.end_headers()
        self.wfile.write(zip_data)

    def _generate_csv_content(self, generator, csv_type):
        """Generate CSV content as string"""
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output)

        if csv_type == 'campaigns':
            writer.writerow(generator.CAMPAIGN_HEADERS)
            for campaign in generator.campaigns:
                writer.writerow(generator._campaign_to_row(campaign))

        elif csv_type == 'ad_groups':
            writer.writerow(generator.AD_GROUP_HEADERS)
            for ad_group in generator.ad_groups:
                writer.writerow(generator._ad_group_to_row(ad_group))

        elif csv_type == 'rsa':
            writer.writerow(["# Assets can be shown in any order, so make sure that they make sense individually or in combination, and don't violate our policies or local law."])
            writer.writerow(["# IMPORTANT: For each responsive search ad, provide at least 5 distinct headlines that do not repeat the same or similar phrases."])
            writer.writerow(generator.RSA_HEADERS)
            for rsa in generator.rsa_ads:
                writer.writerow(generator._rsa_to_row(rsa))

        elif csv_type == 'rda':
            writer.writerow(["# Assets can be shown in any order, so make sure that they make sense individually or in combination, and don't violate our policies or local law."])
            writer.writerow(generator.RDA_HEADERS)
            for rda in generator.rda_ads:
                writer.writerow(generator._rda_to_row(rda))

        elif csv_type == 'negative_keywords':
            writer.writerow(generator.NEGATIVE_KW_HEADERS)
            for nk in generator.negative_keywords:
                writer.writerow(generator._negative_kw_to_row(nk))

        return output.getvalue()

    def handle_validate(self):
        """Validate changes and return validation results"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data.decode('utf-8'))
        except json.JSONDecodeError as e:
            self.send_error(400, f"Invalid JSON: {e}")
            return

        # Create generator with validation
        generator = GoogleAdsBulkGenerator(output_dir=".", validate=True)
        generator.load_from_instructions(data)

        # Get validation results
        result = generator.validation_result

        response = {
            "has_errors": result.has_errors,
            "has_warnings": result.has_warnings,
            "error_count": len(result.errors),
            "warning_count": len(result.warnings),
            "issues": [
                {
                    "severity": issue.severity.value,
                    "entity_type": issue.entity_type,
                    "entity_name": issue.entity_name,
                    "field": issue.field,
                    "message": issue.message,
                    "value": issue.value,
                    "suggestion": issue.suggestion
                }
                for issue in result.issues
            ]
        }

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode('utf-8'))

    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0]}")


def run_server(port=PORT):
    """Run the server"""
    with socketserver.TCPServer(("", port), BulkApprovalHandler) as httpd:
        print(f"""
╔════════════════════════════════════════════════════════════╗
║     Google Ads Bulk Edit Approval Server                  ║
╠════════════════════════════════════════════════════════════╣
║                                                            ║
║  Server running at: http://localhost:{port:<5}               ║
║                                                            ║
║  Open this URL in your browser to use the approval UI.    ║
║                                                            ║
║  Press Ctrl+C to stop the server.                         ║
║                                                            ║
╚════════════════════════════════════════════════════════════╝
""")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Google Ads Bulk Approval Server")
    parser.add_argument("--port", "-p", type=int, default=PORT, help="Port to run server on")
    args = parser.parse_args()

    run_server(args.port)
