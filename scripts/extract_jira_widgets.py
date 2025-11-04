#!/usr/bin/env python3
"""
Extract JIRA widgets from Confluence page HTML.

This module provides functionality to parse Confluence HTML and extract
<ac:structured-macro> JIRA issue widgets while preserving their complete
structure for later re-insertion.
"""

from lxml import html, etree


def extract_jira_widgets(html_content):
    """
    Extract all JIRA issue widgets from Confluence HTML.

    Args:
        html_content (str): The HTML content from Confluence page

    Returns:
        dict: Mapping of issue keys (e.g., 'FHIR-12345') to widget HTML strings

    Example:
        >>> widgets = extract_jira_widgets(confluence_html)
        >>> print(widgets['FHIR-12345'])
        '<ac:structured-macro ac:name="jira">...</ac:structured-macro>'
    """
    doc = html.fromstring(html_content)
    widgets = {}

    # Find all JIRA macro elements
    for macro in doc.xpath('.//ac:structured-macro[@ac:name="jira"]',
                           namespaces={'ac': 'http://www.atlassian.com/schema/confluence/4/ac/'}):

        # Extract the issue key from the macro parameters
        key_param = macro.xpath('.//ac:parameter[@ac:name="key"]/text()',
                               namespaces={'ac': 'http://www.atlassian.com/schema/confluence/4/ac/'})

        if key_param:
            issue_key = key_param[0]
            # Serialize the entire macro element as HTML string
            widget_html = etree.tostring(macro, encoding='unicode')
            widgets[issue_key] = widget_html

    return widgets


def get_widget_element(widget_html):
    """
    Convert widget HTML string back to lxml element for DOM manipulation.

    Args:
        widget_html (str): HTML string of JIRA widget

    Returns:
        lxml.etree.Element: Parsed element ready for DOM insertion

    Example:
        >>> elem = get_widget_element(widgets['FHIR-12345'])
        >>> parent.append(elem)
    """
    return html.fragment_fromstring(widget_html)


if __name__ == '__main__':
    import json
    import sys

    if len(sys.argv) != 2:
        print("Usage: python extract_jira_widgets.py <confluence_json_file>")
        sys.exit(1)

    # Load Confluence page JSON
    with open(sys.argv[1], 'r') as f:
        page_data = json.load(f)

    html_content = page_data['body']['storage']['value']

    # Extract widgets
    widgets = extract_jira_widgets(html_content)

    # Print results
    print(f"Found {len(widgets)} JIRA widgets:")
    for issue_key in sorted(widgets.keys()):
        print(f"  - {issue_key}")

    # Save to file for later use
    output_file = 'jira_widgets.json'
    with open(output_file, 'w') as f:
        json.dump(widgets, f, indent=2)
    print(f"\nSaved to {output_file}")
