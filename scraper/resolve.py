"""Turns what a user typed (a bare domain or a full link) into a URL to
fetch. Deliberately does not guess a website from a plain organization name
(e.g. "FAO") by scraping a search engine: that route runs into bot-detection
walls and would mean guessing the wrong site for an ambiguous name. Instead
the caller is asked for an actual link or domain.
"""

import re


class UnresolvableSource(ValueError):
    pass


def resolve_source(query: str) -> str:
    query = query.strip()

    if re.match(r"^https?://", query, re.I):
        return query

    if re.match(r"^[\w.-]+\.[a-zA-Z]{2,}(/.*)?$", query):
        return "https://" + query

    raise UnresolvableSource(
        f'"{query}" doesn\'t look like a website link or domain. '
        "Paste the actual URL (e.g. https://example.com/page) or a bare "
        "domain (e.g. example.com) instead of just a name."
    )
