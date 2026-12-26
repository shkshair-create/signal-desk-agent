"""Owner-only image command. Image bytes stay in memory."""
import json
import re
import urllib.parse
import urllib.request
import uuid


def image_bana(prompt):
    return "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)


_COMMAND = re.compile(r"^image(?::|\s+banao\b)\s*(.*)$", re.I | re.S)
# Deliberately fail closed; no free-form instructions leave the bot.
_ALLOWED = set("a an the of in on near under behind and with at by blue red green white black yellow purple orange brown pink golden silver wooden stone glass ceramic cup mug bowl plate vase table chair lantern book books pen pencil apple apples fruit dates tree trees palm flower flowers garden mountain mountains river lake ocean sea sky sunset sunrise cloud clouds moon stars desert beach forest waterfall landscape landscape mountains water rain snow realistic watercolor illustration painting sketch simple clean minimal bright soft peaceful small large one two three wooden light colorful geometric pattern architecture mosque masjid courtyard arch arches dome domes carpet prayer rug tasbih lanterns mosque mountain pahad phool darya samandar asmaan chand sitare neela hara safed lakri mez pyala ka ki ke ek aur par mein banao roshni bagh khajoor".split())
_LIMIT = 5_000_000


def image_prompt(text):
    match = _COMMAND.fullmatch(text.strip())
    if not match:
        return None
    prompt = ' '.join(match[1].split())
    if not 1 <= len(prompt) <= 220 or not re.fullmatch(r'[A-Za-z ,.-]+', prompt):
        return ''
    words = re.findall(r'[a-z]+', prompt.lower())
    return prompt if words and set(words) <= _ALLOWED else ''


def send_image(prompt, token, owner, *, opener=urllib.request.urlopen):
    if image_prompt('image: ' + prompt) != prompt:
        raise ValueError('unsupported image prompt')
    if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+', token) or not owner.isdecimal():
        raise ValueError('invalid Telegram configuration')
    scene = 'Family-friendly still life or scenery, no people or animals, no sacred figures: ' + prompt
    req = urllib.request.Request(image_bana(scene), headers={'User-Agent': 'SignalDesk/1.0'})
    with opener(req, timeout=35) as response:
        if urllib.parse.urlsplit(response.geturl()).hostname != 'image.pollinations.ai':
            raise ValueError('unexpected image host')
        kind = response.headers.get_content_type()
        photo = response.read(_LIMIT + 1)
    formats = {'image/jpeg': (b'\xff\xd8\xff', 'jpg'), 'image/png': (b'\x89PNG\r\n\x1a\n', 'png')}
    if kind not in formats or len(photo) > _LIMIT or not photo.startswith(formats[kind][0]):
        raise ValueError('invalid image response')
    boundary = uuid.uuid4().hex
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{owner}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="scene.{formats[kind][1]}"\r\n'
            f'Content-Type: {kind}\r\n\r\n').encode() + photo + f'\r\n--{boundary}--\r\n'.encode()
    url = 'https://api.telegram.org/bot' + token + '/sendPhoto'
    req = urllib.request.Request(url, body, {'Content-Type': 'multipart/form-data; boundary=' + boundary})
    with opener(req, timeout=20) as response:
        if json.loads(response.read(64_000)).get('ok') is not True:
            raise RuntimeError('Telegram rejected photo')
