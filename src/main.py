#!/usr/bin/env python3
"""
RSS Feed to JSON Converter — Apify Actor
Given RSS or Atom feed URLs, returns structured article data.
Uses feedparser library.
"""
import json
import sys
import logging
import urllib.request
import urllib.error
import time
import re
from datetime import datetime

from apify import Actor

log = logging.getLogger(__name__)


def fetch_feed(url, max_items=20, timeout=15):
    """Fetch and parse an RSS/Atom feed using feedparser."""
    import feedparser

    try:
        req = urllib.request.Request(
            url,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml',
            }
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode('utf-8', errors='replace')
    except Exception as e:
        return None, str(e)

    feed = feedparser.parse(raw)
    if feed.bozo and not feed.entries:
        return None, f'Failed to parse feed: {feed.bozo_exception}'

    result = {
        'feed_title': feed.feed.get('title', ''),
        'feed_link': feed.feed.get('link', ''),
        'feed_description': feed.feed.get('subtitle', feed.feed.get('description', '')),
        'feed_language': feed.feed.get('language', ''),
        'entries': [],
    }

    for entry in feed.entries[:max_items]:
        published = None
        for field in ['published_parsed', 'updated_parsed', 'created_parsed']:
            if entry.get(field):
                try:
                    published = time.strftime('%Y-%m-%d %H:%M:%S', entry[field])
                except (TypeError, ValueError):
                    pass
                break

        # Get content
        content = ''
        for field in ['content', 'summary', 'description']:
            if entry.get(field):
                if isinstance(entry[field], list):
                    content = entry[field][0].get('value', '')
                else:
                    content = entry[field]
                break

        # Get author
        author = ''
        if entry.get('author'):
            author = entry['author']
        elif entry.get('authors'):
            author = ', '.join(a.get('name', '') for a in entry['authors'])

        result['entries'].append({
            'title': entry.get('title', ''),
            'link': entry.get('link', ''),
            'published': published or '',
            'author': author,
            'summary': content[:500],
            'tags': [t.get('term', '') for t in entry.get('tags', []) if t.get('term')],
        })

    return result, None


async def main():
    async with Actor:
        input_data = await Actor.get_input() or {}
        feeds = input_data.get('feeds', [])
        max_items = input_data.get('max_items', 10)

        if not feeds:
            await Actor.push_data({'error': 'Provide at least one feed URL'})
            return

        for url in feeds:
            Actor.log.info(f'Fetching: {url}')
            result, error = fetch_feed(url, max_items)

            if error:
                await Actor.push_data({'feed_url': url, 'error': error, 'entries': []})
            else:
                Actor.log.info(f'  {result["feed_title"]}: {len(result["entries"])} entries')
                result['feed_url'] = url
                await Actor.push_data(result)

        Actor.log.info('Done')
