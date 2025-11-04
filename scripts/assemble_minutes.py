#!/usr/bin/env python3
"""
Assemble enhanced meeting minutes with XML DOM manipulation.

This module provides the complete workflow to:
1. Parse original Confluence HTML
2. Preserve document structure (attendees, trackers)
3. Insert enhanced issue discussions
4. Generate valid XHTML for Confluence
"""

from lxml import html, etree
from copy import deepcopy
import re


def find_section_index(doc, section_text):
    """
    Find the index of a section by its heading text.

    Args:
        doc (lxml.html.Element): Parsed HTML document
        section_text (str): Text to search for in headings

    Returns:
        int or None: Index of first element in section, or None if not found
    """
    for i, elem in enumerate(doc):
        if elem.tag in ['h1', 'h2', 'h3', 'h4']:
            if elem.text and section_text.lower() in elem.text.lower():
                return i
    return None


def assemble_enhanced_minutes(original_html, enhanced_sections):
    """
    Assemble complete enhanced minutes preserving original structure.

    Args:
        original_html (str): Original Confluence page HTML
        enhanced_sections (list): List of lxml elements for enhanced content

    Returns:
        str: Complete HTML ready for Confluence upload

    Process:
        1. Parse original HTML
        2. Find agenda/discussion section
        3. Find trackers/attendees section
        4. Preserve: [start -> agenda)
        5. Insert: enhanced_sections
        6. Preserve: [trackers -> end]
        7. Serialize to HTML
        8. Post-process for XHTML compliance
    """
    # Parse original document
    doc = html.fromstring(original_html)

    # Find key sections
    agenda_start = find_section_index(doc, 'agenda')
    if agenda_start is None:
        agenda_start = find_section_index(doc, 'discussion')

    trackers_start = find_section_index(doc, 'trackers')
    if trackers_start is None:
        trackers_start = find_section_index(doc, 'attendees')

    if agenda_start is None or trackers_start is None:
        raise ValueError("Could not find required sections in document")

    # Build new document
    new_doc = etree.Element('div')

    # Part 1: Preserve everything before agenda (title, metadata, etc.)
    print(f"Preserving elements 0-{agenda_start} (before agenda)")
    for i in range(0, agenda_start):
        new_doc.append(deepcopy(doc[i]))

    # Part 2: Add enhanced content
    print(f"Adding {len(enhanced_sections)} enhanced elements")
    for elem in enhanced_sections:
        new_doc.append(elem)

    # Part 3: Preserve from trackers onward (trackers, attendees, etc.)
    print(f"Preserving elements {trackers_start}-{len(doc)} (trackers and after)")
    for i in range(trackers_start, len(doc)):
        new_doc.append(deepcopy(doc[i]))

    # Serialize to HTML
    html_bytes = etree.tostring(new_doc, encoding='utf-8', method='html')
    final_html = html_bytes.decode('utf-8')

    # Remove wrapper div
    final_html = final_html.replace('<div>', '', 1)
    final_html = final_html[::-1].replace('>vid/<'[::-1], '', 1)[::-1]

    return final_html


def post_process_for_xhtml(html_content):
    """
    Post-process HTML for Confluence XHTML compliance.

    This is the ONE ACCEPTABLE use of string manipulation - fixing lxml
    serializer quirks to match Confluence's XHTML requirements.

    Args:
        html_content (str): HTML from lxml serializer

    Returns:
        str: XHTML-compliant HTML

    Changes:
        - <br> -> <br />
        - <hr> -> <hr />
        - <col ...> -> <col ... />
        - <colgroup /> -> <colgroup> (fix lxml bug)
    """
    print("Post-processing for XHTML compliance...")
    print("  NOTE: This is the ONLY acceptable use of string manipulation")

    # Self-closing tags required by Confluence
    html_content = html_content.replace('<br>', '<br />')
    html_content = html_content.replace('<hr>', '<hr />')
    html_content = re.sub(r'<col([^>]*)>', r'<col\1 />', html_content)

    # Fix lxml colgroup serialization bug
    # lxml outputs: <colgroup /><col .../></colgroup>
    # We need: <colgroup><col .../></colgroup>
    html_content = html_content.replace('<colgroup />', '<colgroup>')

    return html_content


def build_complete_minutes(original_json_file, enhanced_sections):
    """
    Complete workflow to build enhanced minutes.

    Args:
        original_json_file (str): Path to Confluence page JSON
        enhanced_sections (list): List of lxml elements for enhanced content

    Returns:
        str: Complete XHTML ready for upload

    Example:
        >>> from markdown_to_html import create_issue_section, parse_simple_markdown
        >>> from extract_jira_widgets import extract_jira_widgets, get_widget_element
        >>>
        >>> # Load original page
        >>> with open('current_page.json') as f:
        ...     page_data = json.load(f)
        >>> original_html = page_data['body']['storage']['value']
        >>>
        >>> # Extract widgets
        >>> widgets = extract_jira_widgets(original_html)
        >>>
        >>> # Build enhanced sections
        >>> sections = []
        >>> for issue_key in ['FHIR-12345', 'FHIR-12346']:
        ...     with open(f'{issue_key}_discussion.md') as f:
        ...         discussion_md = f.read()
        ...     discussion_elems = parse_simple_markdown(discussion_md)
        ...     widget = get_widget_element(widgets[issue_key])
        ...     section = create_issue_section(issue_key, widget, discussion_elems)
        ...     sections.extend(section)
        >>>
        >>> # Assemble complete minutes
        >>> final_html = build_complete_minutes('current_page.json', sections)
    """
    import json

    # Load original page
    with open(original_json_file, 'r') as f:
        page_data = json.load(f)

    original_html = page_data['body']['storage']['value']

    # Assemble with DOM manipulation
    html_content = assemble_enhanced_minutes(original_html, enhanced_sections)

    # Post-process for XHTML
    xhtml_content = post_process_for_xhtml(html_content)

    return xhtml_content


if __name__ == '__main__':
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage: python assemble_minutes.py <original_json> [output_html]")
        sys.exit(1)

    original_json = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'enhanced_minutes.html'

    # For testing, create simple enhanced sections
    from markdown_to_html import create_heading, create_paragraph

    test_sections = [
        create_heading(2, 'Agenda and Meeting Notes'),
        create_paragraph('Enhanced content would go here.')
    ]

    # Build complete minutes
    final_html = build_complete_minutes(original_json, test_sections)

    # Save output
    with open(output_file, 'w') as f:
        f.write(final_html)

    print(f"Enhanced minutes saved to {output_file}")
    print(f"Length: {len(final_html)} characters")
