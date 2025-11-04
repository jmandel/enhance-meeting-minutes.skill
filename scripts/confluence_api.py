#!/usr/bin/env python3
"""
Confluence API helper functions.

This module provides utilities for interacting with Confluence REST API.
"""

import json
import os
import subprocess
import sys
from urllib.parse import quote


def get_env(key, required=True):
    """Get environment variable."""
    value = os.environ.get(key)
    if required and not value:
        print(f"Error: {key} environment variable not set", file=sys.stderr)
        print("Please set it in .env file or export it", file=sys.stderr)
        sys.exit(1)
    return value


def load_dotenv(filepath='.env'):
    """Load environment variables from .env file."""
    if not os.path.exists(filepath):
        return

    with open(filepath) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' in line:
                key, value = line.split('=', 1)
                os.environ[key] = value


def extract_page_id_from_url(url):
    """
    Extract page ID from Confluence URL.

    This function makes an API call to search by title since page IDs
    are not always present in display URLs.

    Args:
        url (str): Confluence page URL

    Returns:
        str: Page ID

    Example:
        >>> url = "https://confluence.hl7.org/display/FHIR/Infrastructure+Minutes+2025-11-03"
        >>> page_id = extract_page_id_from_url(url)
    """
    # Parse URL to extract space and title
    # Format: https://{base}/display/{space}/{title}
    parts = url.split('/display/')
    if len(parts) != 2:
        raise ValueError(f"Invalid Confluence URL format: {url}")

    base_url = parts[0]
    path_parts = parts[1].split('/')
    if len(path_parts) < 2:
        raise ValueError(f"Invalid Confluence URL format: {url}")

    space_key = path_parts[0]
    title = path_parts[1].replace('+', ' ')

    # Search for page by title
    confluence_url = get_env('CONFLUENCE_URL', required=False) or base_url
    confluence_user = get_env('CONFLUENCE_USER')
    confluence_token = get_env('CONFLUENCE_TOKEN')

    search_url = f"{confluence_url}/rest/api/content"
    params = f"?title={quote(title)}&spaceKey={space_key}&expand=version"

    result = subprocess.run([
        'curl', '-s',
        '-u', f'{confluence_user}:{confluence_token}',
        search_url + params
    ], capture_output=True, text=True)

    if result.returncode != 0:
        raise RuntimeError(f"Failed to search for page: {result.stderr}")

    data = json.loads(result.stdout)

    if not data.get('results'):
        raise ValueError(f"No page found with title '{title}' in space '{space_key}'")

    return data['results'][0]['id']


def download_page(page_id, output_file='current_page.json'):
    """
    Download Confluence page content.

    API Endpoint: GET /rest/api/content/{pageId}?expand=body.storage,version

    Args:
        page_id (str): Confluence page ID
        output_file (str): Output filename

    Returns:
        dict: Page data

    Example:
        >>> page_data = download_page('123456')
        >>> print(page_data['title'])
    """
    confluence_url = get_env('CONFLUENCE_URL')
    confluence_user = get_env('CONFLUENCE_USER')
    confluence_token = get_env('CONFLUENCE_TOKEN')

    url = f"{confluence_url}/rest/api/content/{page_id}?expand=body.storage,version"

    print(f"Downloading page {page_id} from {confluence_url}...")

    result = subprocess.run([
        'curl', '-s',
        '-u', f'{confluence_user}:{confluence_token}',
        url
    ], capture_output=True, text=True)

    if result.returncode != 0:
        raise RuntimeError(f"Failed to download page: {result.stderr}")

    page_data = json.loads(result.stdout)

    if 'statusCode' in page_data and page_data['statusCode'] >= 400:
        raise RuntimeError(f"API error: {page_data.get('message', 'Unknown error')}")

    # Save to file
    with open(output_file, 'w') as f:
        json.dump(page_data, f, indent=2)

    print(f"Downloaded page: {page_data['title']}")
    print(f"  Version: {page_data['version']['number']}")
    print(f"  HTML length: {len(page_data['body']['storage']['value'])} characters")
    print(f"  Saved to: {output_file}")

    return page_data


if __name__ == '__main__':
    import sys

    # Load .env file if present
    load_dotenv()

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python confluence_api.py <page_id>")
        print("  python confluence_api.py <confluence_url>")
        print()
        print("Examples:")
        print("  python confluence_api.py 123456")
        print("  python confluence_api.py https://confluence.hl7.org/display/FHIR/Minutes")
        sys.exit(1)

    arg = sys.argv[1]

    # Determine if argument is page ID or URL
    if arg.startswith('http'):
        print(f"Extracting page ID from URL: {arg}")
        page_id = extract_page_id_from_url(arg)
        print(f"Found page ID: {page_id}")
    else:
        page_id = arg

    # Download page
    page_data = download_page(page_id)
