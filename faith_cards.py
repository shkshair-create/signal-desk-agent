"""Keyless cards: python faith_cards.py namaz | python faith_cards.py ayaat 112:1."""
import argparse
import json
import math
import re
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


def read_data(url):
    with urlopen(Request(url, headers={'Accept': 'application/json',
                                      'User-Agent': 'SignalDeskFaithCards/1.0'}), timeout=10) as response:
        raw = response.read(131073)
    if len(raw) > 131072:
        raise ValueError('API reply too large')
    data = json.loads(raw)
    if data.get('code') != 200:
        raise ValueError('API request failed')
    return data['data']


def namaz():
    lat, lon = '17.385', '78.4867'
    day = datetime.now(ZoneInfo('Asia/Kolkata')).strftime('%d-%m-%Y')
    params = urlencode(dict(latitude=lat, longitude=lon, method=1, school=1,
                            calendarMethod='MATHEMATICAL'))
    base = 'https://api.aladhan.com/v1/'
    data = read_data(base + 'timings/' + day + '?' + params)
    qibla = float(read_data(base + 'qibla/' + lat + '/' + lon)['direction'])
    if not math.isfinite(qibla) or not 0 <= qibla < 360:
        raise ValueError('Invalid qibla bearing')
    hijri = data['date']['hijri']
    if hijri['method'] != 'MATHEMATICAL' or data['date']['gregorian']['date'] != day:
        raise ValueError('Unexpected calendar result')
    lines = ['Hyderabad, India | ' + day + ' | IST',
             'Hijri (hisabi): ' + ' '.join((hijri['day'], hijri['month']['en'], hijri['year'])) + ' AH']
    for name in ('Fajr', 'Sunrise', 'Dhuhr', 'Asr', 'Maghrib', 'Isha'):
        lines.append(name + ': ' + data['timings'][name])
    lines += [f'Qibla: {qibla:.1f} degrees clockwise from true north',
              'AlAdhan | Karachi method, Hanafi Asr. Local masjid and moon sighting may differ.']
    return '\n'.join(lines)


def ayaat(reference):
    if not re.fullmatch(r'[0-9]{1,3}:[0-9]{1,3}', reference):
        raise ValueError('Use a surah:ayah reference, e.g. 112:1')
    surah, ayah = map(int, reference.split(':'))
    if not 1 <= surah <= 114 or not 1 <= ayah <= 286:
        raise ValueError('Invalid surah:ayah reference')
    ref = f'{surah}:{ayah}'
    url = 'https://api.alquran.cloud/v1/ayah/' + ref + '/editions/quran-uthmani,ur.kanzuliman'
    editions = {item['edition']['identifier']: item for item in read_data(url)}
    arabic, urdu = (editions[k] for k in ('quran-uthmani', 'ur.kanzuliman'))
    for entry in (arabic, urdu):
        if entry['surah']['number'] != surah or entry['numberInSurah'] != ayah or not entry['text']:
            raise ValueError('Unexpected ayah result')
    return '\n\n'.join((arabic['text'], urdu['text'],
                        arabic['surah']['englishName'] + ' ' + ref +
                        ' | Kanzul Iman — Ahmed Raza Khan | AlQuran Cloud'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('namaz')
    commands.add_parser('ayaat').add_argument('reference')
    args = parser.parse_args()
    try:
        print(namaz() if args.command == 'namaz' else ayaat(args.reference))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.exit(1, f'Card unavailable: {exc}\n')


if __name__ == '__main__':
    main()
