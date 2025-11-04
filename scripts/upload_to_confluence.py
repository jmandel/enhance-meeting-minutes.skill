#!/usr/bin/env python3
"""
Upload enhanced minutes to Confluence.

This module handles the Confluence REST API upload with proper error handling.
"""

import json
import os
import subprocess


def upload_to_confluence(page_id, html_content, version_number, title=None):
    """
    Upload HTML content to Confluence page.

    Args:
        page_id (str): Confluence page ID
        html_content (str): XHTML content to upload
        version_number (int): Current version number (will increment by 1)
        title (str, optional): Page title (uses existing if not provided)

    Returns:
        dict: Response from Confluence API

    Raises:
        RuntimeError: If upload fails

    Example:
        >>> with open('enhanced_minutes.html') as f:
        ...     html_content = f.read()
        >>> response = upload_to_confluence(
        ...     page_id='123456',
        ...     html_content=html_content,
        ...     version_number=7
        ... )
    """
    # Get page info if title not provided
    if title is None:
        print("Fetching current page title...")
        result = subprocess.run([
            'curl', '-s',
            '-u', f"{os.environ.get('CONFLUENCE_USER')}:{os.environ.get('CONFLUENCE_TOKEN')}",
            f"{os.environ.get('CONFLUENCE_URL')}/rest/api/content/{page_id}"
        ], capture_output=True, text=True)

        if result.returncode != 0:
            raise RuntimeError(f"Failed to fetch page info: {result.stderr}")

        page_data = json.loads(result.stdout)
        title = page_data['title']

    # Prepare update payload
    update_payload = {
        "version": {"number": version_number + 1},
        "title": title,
        "type": "page",
        "body": {
            "storage": {
                "value": html_content,
                "representation": "storage"
            }
        }
    }

    # Write payload to temp file (easier than escaping for curl)
    payload_file = '/tmp/confluence_update.json'
    with open(payload_file, 'w') as f:
        json.dump(update_payload, f)

    # Upload to Confluence
    print(f"Uploading to Confluence (version {version_number} -> {version_number + 1})...")
    result = subprocess.run([
        'curl', '-s', '-w', '\\nHTTP_CODE:%{http_code}',
        '-X', 'PUT',
        '-H', 'Content-Type: application/json',
        '-u', f"{os.environ.get('CONFLUENCE_USER')}:{os.environ.get('CONFLUENCE_TOKEN')}",
        f"{os.environ.get('CONFLUENCE_URL')}/rest/api/content/{page_id}",
        '-d', f'@{payload_file}'
    ], capture_output=True, text=True)

    # Parse response
    output = result.stdout
    if 'HTTP_CODE:' in output:
        body, status_line = output.rsplit('HTTP_CODE:', 1)
        http_code = int(status_line.strip())
    else:
        body = output
        http_code = 0

    # Check for errors
    if http_code >= 400 or result.returncode != 0:
        print(f"Upload failed with HTTP {http_code}")
        print(f"Response: {body}")
        raise RuntimeError(f"Failed to upload to Confluence: HTTP {http_code}")

    print(f"Successfully uploaded! HTTP {http_code}")

    # Parse and return response
    try:
        response_data = json.loads(body)
        return response_data
    except json.JSONDecodeError:
        return {"status": "success", "http_code": http_code, "raw_response": body}


def upload_from_file(page_id, html_file, current_version_file):
    """
    Convenience function to upload from files.

    Args:
        page_id (str): Confluence page ID
        html_file (str): Path to HTML file
        current_version_file (str): Path to JSON with current page version

    Returns:
        dict: Response from Confluence API

    Example:
        >>> response = upload_from_file(
        ...     page_id='123456',
        ...     html_file='enhanced_minutes.html',
        ...     current_version_file='current_page.json'
        ... )
    """
    # Load HTML content
    with open(html_file, 'r') as f:
        html_content = f.read()

    # Load current version
    with open(current_version_file, 'r') as f:
        page_data = json.load(f)

    version_number = page_data['version']['number']
    title = page_data['title']

    # Upload
    return upload_to_confluence(page_id, html_content, version_number, title)


if __name__ == '__main__':
    import sys

    if len(sys.argv) != 4:
        print("Usage: python upload_to_confluence.py <page_id> <html_file> <current_version_json>")
        print()
        print("Required environment variables:")
        print("  CONFLUENCE_URL - Base URL (e.g., https://confluence.example.com)")
        print("  CONFLUENCE_USER - Username or email")
        print("  CONFLUENCE_TOKEN - API token or password")
        sys.exit(1)

    # Check environment variables
    required_vars = ['CONFLUENCE_URL', 'CONFLUENCE_USER', 'CONFLUENCE_TOKEN']
    missing = [var for var in required_vars if not os.environ.get(var)]
    if missing:
        print(f"Error: Missing environment variables: {', '.join(missing)}")
        sys.exit(1)

    page_id = sys.argv[1]
    html_file = sys.argv[2]
    version_file = sys.argv[3]

    try:
        response = upload_from_file(page_id, html_file, version_file)
        print("Upload successful!")
        print(f"New version: {response.get('version', {}).get('number', 'unknown')}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
