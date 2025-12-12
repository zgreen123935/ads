#!/usr/bin/env python3
"""
Output Manager for Google Ads Bulk Generator

Handles date-based output folder organization.
All outputs for a given day go into the same folder: output/YYYY-MM-DD/
"""

import os
from datetime import datetime


def get_output_dir(base_dir: str = None) -> str:
    """
    Get or create the output directory for today's date.

    Args:
        base_dir: Base directory for outputs. Defaults to project root/output.

    Returns:
        Path to today's output directory (e.g., output/2025-12-12/)
    """
    if base_dir is None:
        # Default to project root's output folder
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        base_dir = os.path.join(project_root, "output")

    # Create date-based subfolder
    today = datetime.now().strftime("%Y-%m-%d")
    output_dir = os.path.join(base_dir, today)

    # Ensure directory exists
    os.makedirs(output_dir, exist_ok=True)

    return output_dir


def get_timestamped_filename(prefix: str, extension: str = "csv") -> str:
    """
    Generate a timestamped filename.

    Args:
        prefix: Filename prefix (e.g., "responsive_search_ads")
        extension: File extension without dot (default: "csv")

    Returns:
        Timestamped filename (e.g., "responsive_search_ads_143052.csv")
    """
    timestamp = datetime.now().strftime("%H%M%S")
    return f"{prefix}_{timestamp}.{extension}"


def list_todays_outputs(base_dir: str = None) -> list:
    """
    List all output files generated today.

    Returns:
        List of file paths in today's output directory
    """
    output_dir = get_output_dir(base_dir)
    if not os.path.exists(output_dir):
        return []

    files = []
    for f in os.listdir(output_dir):
        filepath = os.path.join(output_dir, f)
        if os.path.isfile(filepath):
            files.append(filepath)

    return sorted(files)
