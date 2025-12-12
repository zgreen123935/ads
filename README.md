# Google Ads Bulk Operations Tool

A tool for generating Google Ads bulk upload CSV files from natural language instructions or Google Ads Editor exports.

## Project Structure

```
.
├── main.py              # Main entry point - use this for all operations
├── input/               # Drop CSV files here for ad-hoc processing
│   └── upload-results/  # Drop Google Ads upload results for error handling
├── output/              # Generated files (organized by date)
│   └── YYYY-MM-DD/      # Each day's outputs in their own folder
├── src/                 # Source code
│   ├── google_ads_bulk_generator.py   # Core CSV generator
│   ├── import_google_ads_export.py    # Google Ads Editor import
│   ├── bulk_approval_server.py        # Web UI server
│   ├── bulk_approval_ui.html          # Approval UI interface
│   └── output_manager.py              # Date-based output handling
├── templates/           # CSV templates and example files
│   ├── example_instructions.json      # Example instructions format
│   └── *_template.csv                 # Google Ads CSV templates
└── knowledge/           # Reference documentation
    └── *.md             # Product and URL documentation
```

## Quick Start

### 1. Process CSV Files from Input Folder

Drop Google Ads Editor export CSV files into the `input/` folder, then run:

```bash
python main.py process-input
```

This will import all CSV files and save the combined output to today's output folder.

### 2. Import a Specific File

```bash
python main.py import --file input/my_export.csv
```

### 3. Generate CSVs from Instructions

Create a JSON instructions file (see `templates/example_instructions.json`) and run:

```bash
python main.py generate --instructions templates/example_instructions.json
```

### 4. Start the Approval UI

For a visual interface to review and approve changes:

```bash
python main.py server
```

Then open http://localhost:8080 in your browser.

### 5. Check Today's Outputs

```bash
python main.py status
```

## Output Organization

All generated files are automatically organized by date:

```
output/
├── 2025-12-12/
│   ├── responsive_search_ads_143052.csv
│   ├── negative_keywords_143052.csv
│   └── imported_account_150230.json
├── 2025-12-13/
│   └── ...
```

Multiple runs on the same day will add files to the same date folder.

## Commands Reference

| Command | Description |
|---------|-------------|
| `python main.py import -f FILE` | Import a Google Ads Editor export CSV |
| `python main.py generate -i FILE` | Generate CSVs from JSON instructions |
| `python main.py process-input` | Process all CSVs in input/ folder |
| `python main.py server` | Start the bulk approval web UI |
| `python main.py status` | List today's output files |

## Input Folder

The `input/` folder is for dropping ad-hoc CSV files for processing:

1. Export your campaigns from Google Ads Editor
2. Save the CSV file to the `input/` folder
3. Run `python main.py process-input`
4. Find the processed JSON in the `output/YYYY-MM-DD/` folder

### Upload Results (Error Handling)

The `input/upload-results/` folder is for processing Google Ads upload errors:

1. Upload your CSV to Google Ads Editor
2. If errors occur, export the error report
3. Drop the error file into `input/upload-results/`
4. The upload-error-handler agent will:
   - Parse errors
   - Generate corrected `_v2.csv` files
   - Provide a summary of fixes applied

## Supported Entity Types

- Campaigns
- Ad Groups
- Responsive Search Ads (RSA)
- Responsive Display Ads (RDA)
- Negative Keywords (Ad Group and Campaign level)

## Validation

The tool validates all entities against Google Ads requirements:

- Character limits (headlines, descriptions, URLs)
- Required fields
- Valid enum values (match types, bid strategies, etc.)
- Text quality checks (prohibited characters, excessive caps)

Use `--no-validate` to skip validation if needed.
