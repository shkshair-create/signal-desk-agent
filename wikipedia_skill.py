"""Keyless Wikipedia summaries for explicit lookup commands."""
import json
import re
import urllib.parse
import urllib.request


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return json.loads(self.payload)


class _Requests:
    @staticmethod
    def get(url):
        request = urllib.request.Request(url, headers={'User-Agent': 'SignalDeskWikipedia/1.0 (GitHub: shkshair-create/signal-desk-agent)', 'Accept': 'application/json'})
        with urllib.request.urlopen(request, timeout=10) as response:
            return _Response(response.read(128_000))


# Small standard-library adapter: no new runtime dependency.
requests = _Requests()


def wikipedia_jaano(sawal, lang="ur"):
    url = "https://" + lang + ".wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(sawal)
    r = requests.get(url)
    jawab = r.json().get("extract", "")
    return jawab if jawab else "Kuch nahi mila bhai"


def wikipedia_topic(text):
    m = re.fullmatch(r'wikipedia(?::|\s+)\s*(.*)', text.strip(), re.I)
    if not m:
        m = re.fullmatch(r'(.*?)\s+(?:ke baare mein batao|ke bare mein batao)', text.strip(), re.I)
    if not m:
        return None
    topic = m[1].strip()
    lang = 'ur'
    if re.match(r'^(?:ur|hi|en):', topic, re.I):
        lang, topic = topic.split(':', 1)
    topic = ' '.join(topic.split())
    if not 1 <= len(topic) <= 160 or any(c in topic for c in '/?#\\') or topic in ('.', '..'):
        return ('ur', '')
    return lang.lower(), topic
