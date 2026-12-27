"""Offline Urdu transliteration. Roman Urdu spelling is not reversible."""
import re
import unicodedata

_PAIRS = dict(zip('اآبپتٹثجچحخدڈذرڑزژسشصضطظعغفقکگلمنںوہھیئےؤأإَُِْ',
    'a aa b p t tt s j ch h kh d dd z r rr z zh s sh s z t z a gh f q k g l m n n w h h y y e o a i a i u _'.split()))
_PAIRS.update({'بھ':'bh','پھ':'ph','تھ':'th','ٹھ':'tth','جھ':'jh','چھ':'chh','دھ':'dh','ڈھ':'ddh','کھ':'kha','گھ':'gh','ك':'k','ي':'y','ه':'h','۔':'.','،':',','؟':'?'})
_REV = {v:k for k,v in _PAIRS.items() if len(k)==1 and k not in 'كيهأإَُِْذثصضطظحںئؤ'}
_REV.update({'a':'ا','i':'ی','u':'و','o':'و','e':'ے','s':'س','z':'ز','h':'ہ','n':'ن','kh':'خ','gh':'غ','bh':'بھ','ph':'پھ','th':'تھ','jh':'جھ','chh':'چھ','dh':'دھ','.' :'۔'})


def _convert(text, mapping):
    pattern = '|'.join(re.escape(k) for k in sorted(mapping, key=len, reverse=True))
    return re.sub(pattern, lambda item: mapping[item[0]], text)


def to_roman(text):
    """Transliterate written characters without guessing unwritten vowels."""
    return _convert(unicodedata.normalize('NFC', text).replace('ـ','').replace('ْ',''), _PAIRS)


def to_urdu(text):
    """Approximate Urdu spelling using longest matching Roman tokens."""
    return _convert(text.lower(), _REV)


if __name__ == '__main__':
    assert to_roman('کام،') == 'kam,'
    assert to_urdu('kam') == 'کام'
    print(to_roman('پاکستان'), to_urdu('pakstan'))
