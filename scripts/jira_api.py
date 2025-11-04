#!/usr/bin/env python3
"""
JIRA API helper functions.

This module provides utilities for interacting with JIRA REST API.
Supports both authenticated and unauthenticated access (for public JIRA instances).
"""

import json
import os
import subprocess
import sys


def get_env(key, required=False):
    """Get environment variable."""
    value = os.environ.get(key)
    if required and not value:
        print(f"Error: {key} environment variable not set", file=sys.stderr)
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


def download_issue(issue_key, output_file=None):
    """
    Download JIRA issue details.

    API Endpoint: GET /rest/api/2/issue/{issueKey}

    Args:
        issue_key (str): JIRA issue key (e.g., 'FHIR-12345')
        output_file (str): Output filename (defaults to {issue_key}.json)

    Returns:
        dict: Issue data

    Example:
        >>> issue = download_issue('FHIR-12345')
        >>> print(issue['fields']['summary'])
    """
    jira_url = get_env('JIRA_URL', required=False) or 'https://jira.hl7.org'
    jira_user = get_env('JIRA_USER', required=False)
    jira_token = get_env('JIRA_TOKEN', required=False)

    # Remove /browse suffix if present
    if '/browse' in jira_url:
        jira_url = jira_url.replace('/browse', '')

    url = f"{jira_url}/rest/api/2/issue/{issue_key}"

    if output_file is None:
        output_file = f"{issue_key}.json"

    print(f"Downloading issue {issue_key}...")

    # Build curl command
    curl_cmd = ['curl', '-s']

    # Add authentication if available
    if jira_user and jira_token:
        curl_cmd.extend(['-u', f'{jira_user}:{jira_token}'])
        print(f"  Using authenticated access")
    else:
        print(f"  Using unauthenticated access (public)")

    curl_cmd.append(url)

    result = subprocess.run(curl_cmd, capture_output=True, text=True)

    if result.returncode != 0:
        raise RuntimeError(f"Failed to download issue: {result.stderr}")

    issue_data = json.loads(result.stdout)

    if 'errorMessages' in issue_data:
        raise RuntimeError(f"API error: {', '.join(issue_data['errorMessages'])}")

    # Save to file
    with open(output_file, 'w') as f:
        json.dump(issue_data, f, indent=2)

    print(f"Downloaded: {issue_data['key']}")
    print(f"  Summary: {issue_data['fields']['summary']}")
    print(f"  Status: {issue_data['fields']['status']['name']}")
    if issue_data['fields'].get('resolution'):
        print(f"  Resolution: {issue_data['fields']['resolution']['name']}")
    print(f"  Saved to: {output_file}")

    return issue_data


def extract_issue_summary(issue_data):
    """
    Extract key fields from issue data for background context.

    Args:
        issue_data (dict): Issue data from API

    Returns:
        dict: Extracted summary fields
    """
    fields = issue_data['fields']

    summary = {
        'key': issue_data['key'],
        'summary': fields.get('summary', ''),
        'status': fields.get('status', {}).get('name', 'Unknown'),
        'resolution': fields.get('resolution', {}).get('name', None),
        'description': fields.get('description', ''),
        'issue_type': fields.get('issuetype', {}).get('name', 'Unknown'),
        'created': fields.get('created', ''),
        'updated': fields.get('updated', ''),
    }

    # Extract recent comments (last 3)
    comments = fields.get('comment', {}).get('comments', [])
    summary['recent_comments'] = [
        {
            'author': c.get('author', {}).get('displayName', 'Unknown'),
            'created': c.get('created', ''),
            'body': c.get('body', '')
        }
        for c in comments[-3:]
    ]

    return summary


def create_background_file(issue_key, output_file=None):
    """
    Create a markdown background file for an issue.

    Args:
        issue_key (str): JIRA issue key
        output_file (str): Output markdown filename

    Returns:
        str: Path to created markdown file

    Example:
        >>> create_background_file('FHIR-12345')
        Created: FHIR-12345-background.md
    """
    # Download issue
    issue_data = download_issue(issue_key)

    # Extract summary
    summary = extract_issue_summary(issue_data)

    if output_file is None:
        output_file = f"{issue_key}-background.md"

    # Create markdown content
    md_content = f"""# {summary['key']} Background

## Summary
{summary['summary']}

## Type
{summary['issue_type']}

## Status
{summary['status']}

## Resolution
{summary['resolution'] or 'None'}

## Description
{summary['description'] or 'No description available'}

"""

    if summary['recent_comments']:
        md_content += "## Recent Comments\n\n"
        for comment in summary['recent_comments']:
            md_content += f"**{comment['author']}** ({comment['created']}):\n"
            md_content += f"{comment['body']}\n\n"

    md_content += """---
**REMEMBER**: This is BACKGROUND CONTEXT ONLY.
Do NOT claim any of this was discussed in today's meeting.
The transcript is the ONLY source of truth for what happened today.
"""

    # Write markdown file
    with open(output_file, 'w') as f:
        f.write(md_content)

    print(f"Created: {output_file}")

    return output_file


if __name__ == '__main__':
    import sys

    # Load .env file if present
    load_dotenv()

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python jira_api.py <issue_key> [--background]")
        print()
        print("Examples:")
        print("  python jira_api.py FHIR-12345")
        print("  python jira_api.py FHIR-12345 --background")
        print()
        print("Options:")
        print("  --background  Create markdown background file")
        sys.exit(1)

    issue_key = sys.argv[1]
    create_background = '--background' in sys.argv

    if create_background:
        create_background_file(issue_key)
    else:
        download_issue(issue_key)
