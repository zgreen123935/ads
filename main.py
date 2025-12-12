#!/usr/bin/env python3
"""
Google Ads Bulk Operations Tool

Main entry point for the Google Ads bulk upload generator.
Provides a unified interface for all operations.

Usage:
    python main.py import --file input/export.csv
    python main.py generate --instructions templates/example_instructions.json
    python main.py server
    python main.py process-input
"""

import argparse
import os
import sys
import glob
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from google_ads_bulk_generator import GoogleAdsBulkGenerator, parse_instructions_file
from import_google_ads_export import GoogleAdsImporter
from output_manager import get_output_dir, get_timestamped_filename, list_todays_outputs


def cmd_import(args):
    """Import a Google Ads Editor export file"""
    if not os.path.exists(args.file):
        print(f"Error: File not found: {args.file}")
        return 1

    importer = GoogleAdsImporter()
    importer.import_file(args.file)

    data = importer.to_json()
    if not data:
        print("No data imported.")
        return 1

    # Save to output directory
    output_dir = get_output_dir()
    output_file = os.path.join(output_dir, get_timestamped_filename("imported_account", "json"))
    importer.save_json(output_file)

    print(f"\n{importer.summary()}")
    print(f"\nSaved to: {output_file}")
    return 0


def cmd_generate(args):
    """Generate CSV files from instructions"""
    if not os.path.exists(args.instructions):
        print(f"Error: File not found: {args.instructions}")
        return 1

    output_dir = get_output_dir()
    instructions = parse_instructions_file(args.instructions)

    generator = GoogleAdsBulkGenerator(output_dir=output_dir, validate=not args.no_validate)
    generator.load_from_instructions(instructions)

    # Show validation results
    validation = generator.validation_result
    if validation.issues:
        print(validation)
        print()

    if validation.has_errors and not args.no_validate:
        print("Validation failed. Use --no-validate to generate files anyway.")
        return 1

    # Generate files
    generated = generator.generate_all(prefix=args.prefix or "")

    if generated:
        print("Generated files:")
        for file_type, filepath in generated.items():
            print(f"  {file_type}: {filepath}")
    else:
        print("No entities to generate.")

    return 0


def cmd_server(args):
    """Start the bulk approval UI server"""
    from bulk_approval_server import run_server
    run_server(args.port)
    return 0


def cmd_process_input(args):
    """Process all CSV files in the input folder"""
    project_root = os.path.dirname(os.path.abspath(__file__))
    input_dir = os.path.join(project_root, "input")

    # Find all CSV files in input folder
    csv_files = glob.glob(os.path.join(input_dir, "*.csv"))

    if not csv_files:
        print("No CSV files found in input/ folder.")
        print("Drop Google Ads Editor export CSV files into input/ to process them.")
        return 0

    print(f"Found {len(csv_files)} CSV file(s) to process:\n")

    importer = GoogleAdsImporter()

    for csv_file in csv_files:
        print(f"Processing: {os.path.basename(csv_file)}")
        importer.import_file(csv_file)

    data = importer.to_json()
    if not data:
        print("\nNo data imported from any files.")
        return 1

    # Save to output directory
    output_dir = get_output_dir()
    output_file = os.path.join(output_dir, get_timestamped_filename("combined_import", "json"))
    importer.save_json(output_file)

    print(f"\n{importer.summary()}")
    print(f"\nCombined output saved to: {output_file}")
    return 0


def cmd_status(args):
    """Show today's output files"""
    files = list_todays_outputs()

    if not files:
        print("No output files generated today.")
        return 0

    output_dir = get_output_dir()
    print(f"Today's outputs ({os.path.basename(output_dir)}):\n")

    for f in files:
        size = os.path.getsize(f)
        name = os.path.basename(f)
        print(f"  {name} ({size:,} bytes)")

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Google Ads Bulk Operations Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Import a Google Ads Editor export
  python main.py import --file input/export.csv

  # Generate CSVs from instructions file
  python main.py generate --instructions templates/example_instructions.json

  # Process all CSV files in input folder
  python main.py process-input

  # Start the approval UI server
  python main.py server

  # Check today's output files
  python main.py status
"""
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Import command
    import_parser = subparsers.add_parser("import", help="Import Google Ads Editor export")
    import_parser.add_argument("--file", "-f", required=True, help="CSV file to import")

    # Generate command
    gen_parser = subparsers.add_parser("generate", help="Generate CSV files from instructions")
    gen_parser.add_argument("--instructions", "-i", required=True, help="JSON instructions file")
    gen_parser.add_argument("--prefix", "-p", default="", help="Output filename prefix")
    gen_parser.add_argument("--no-validate", action="store_true", help="Skip validation")

    # Server command
    server_parser = subparsers.add_parser("server", help="Start bulk approval UI server")
    server_parser.add_argument("--port", "-p", type=int, default=8080, help="Server port")

    # Process input command
    subparsers.add_parser("process-input", help="Process all CSV files in input folder")

    # Status command
    subparsers.add_parser("status", help="Show today's output files")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    commands = {
        "import": cmd_import,
        "generate": cmd_generate,
        "server": cmd_server,
        "process-input": cmd_process_input,
        "status": cmd_status,
    }

    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
