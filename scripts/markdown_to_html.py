#!/usr/bin/env python3
"""
Convert markdown content to lxml HTML elements for Confluence.

This module provides utilities to convert markdown-formatted meeting notes
into proper lxml element trees for insertion into Confluence pages.
"""

from lxml import etree, html
import re


def create_heading(level, text):
    """
    Create a heading element.

    Args:
        level (int): Heading level (1-6)
        text (str): Heading text

    Returns:
        lxml.etree.Element: Heading element (h1-h6)
    """
    h = etree.Element(f'h{level}')
    h.text = text
    return h


def create_paragraph(text):
    """
    Create a paragraph element.

    Args:
        text (str): Paragraph text

    Returns:
        lxml.etree.Element: Paragraph element
    """
    p = etree.Element('p')
    p.text = text
    return p


def create_list(items, ordered=False):
    """
    Create a list element.

    Args:
        items (list): List of text items
        ordered (bool): True for ordered list (ol), False for unordered (ul)

    Returns:
        lxml.etree.Element: List element (ul or ol)
    """
    list_elem = etree.Element('ol' if ordered else 'ul')
    for item in items:
        li = etree.SubElement(list_elem, 'li')
        li.text = item
    return list_elem


def parse_simple_markdown(markdown_text):
    """
    Parse simple markdown text into lxml elements.

    Supports:
    - Headings (## Heading, ### Heading)
    - Paragraphs (blank line separated)
    - Bullet lists (- item or * item)
    - Numbered lists (1. item)

    Args:
        markdown_text (str): Markdown formatted text

    Returns:
        list: List of lxml.etree.Element objects

    Example:
        >>> md = '''
        ... ## Discussion
        ...
        ... We discussed several options:
        ... - Option A: Fast but risky
        ... - Option B: Slow but safe
        ...
        ... Decision: We chose Option B.
        ... '''
        >>> elements = parse_simple_markdown(md)
    """
    elements = []
    lines = markdown_text.strip().split('\n')
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        # Skip empty lines
        if not line:
            i += 1
            continue

        # Heading
        if line.startswith('##'):
            match = re.match(r'^(#{2,6})\s+(.+)$', line)
            if match:
                level = len(match.group(1))
                text = match.group(2)
                elements.append(create_heading(level, text))
            i += 1

        # Unordered list
        elif line.startswith('- ') or line.startswith('* '):
            items = []
            while i < len(lines):
                list_line = lines[i].strip()
                if list_line.startswith('- ') or list_line.startswith('* '):
                    items.append(list_line[2:].strip())
                    i += 1
                elif not list_line:
                    i += 1
                    break
                else:
                    break
            if items:
                elements.append(create_list(items, ordered=False))

        # Ordered list
        elif re.match(r'^\d+\.\s', line):
            items = []
            while i < len(lines):
                list_line = lines[i].strip()
                if re.match(r'^\d+\.\s', list_line):
                    items.append(re.sub(r'^\d+\.\s+', '', list_line))
                    i += 1
                elif not list_line:
                    i += 1
                    break
                else:
                    break
            if items:
                elements.append(create_list(items, ordered=True))

        # Paragraph
        else:
            para_lines = [line]
            i += 1
            # Collect continuation lines
            while i < len(lines):
                next_line = lines[i].strip()
                if not next_line:
                    i += 1
                    break
                if (next_line.startswith('#') or
                    next_line.startswith('- ') or
                    next_line.startswith('* ') or
                    re.match(r'^\d+\.\s', next_line)):
                    break
                para_lines.append(next_line)
                i += 1
            para_text = ' '.join(para_lines)
            elements.append(create_paragraph(para_text))

    return elements


def create_issue_section(issue_key, jira_widget, discussion_elements):
    """
    Create a complete issue section with JIRA widget and discussion.

    Args:
        issue_key (str): JIRA issue key (e.g., 'FHIR-12345')
        jira_widget (lxml.etree.Element or str): JIRA widget element or HTML string
        discussion_elements (list): List of lxml elements for discussion content

    Returns:
        list: List of elements forming complete issue section

    Example:
        >>> from extract_jira_widgets import get_widget_element
        >>> widget = get_widget_element(widgets['FHIR-12345'])
        >>> discussion = parse_simple_markdown(markdown_content)
        >>> section = create_issue_section('FHIR-12345', widget, discussion)
    """
    section = []

    # Add heading
    h3 = etree.Element('h3')
    h3.text = issue_key
    section.append(h3)

    # Add JIRA widget
    if isinstance(jira_widget, str):
        widget_elem = html.fragment_fromstring(jira_widget)
    else:
        widget_elem = jira_widget
    section.append(widget_elem)

    # Add discussion elements
    section.extend(discussion_elements)

    return section


if __name__ == '__main__':
    import sys

    if len(sys.argv) != 2:
        print("Usage: python markdown_to_html.py <markdown_file>")
        sys.exit(1)

    # Read markdown file
    with open(sys.argv[1], 'r') as f:
        markdown_content = f.read()

    # Parse to elements
    elements = parse_simple_markdown(markdown_content)

    # Print HTML output
    print("Generated HTML elements:")
    for elem in elements:
        html_str = etree.tostring(elem, encoding='unicode', pretty_print=True)
        print(html_str)
