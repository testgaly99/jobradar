"""Nur flüchtige künstliche Testschlüssel und Token, kein Zugang zu Konten."""
import base64
import json
import os
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@pytest.fixture(scope='module')
def key():
    return rsa.generate_private_key(public_exponent=65537, key_size=3072)


def pem(key):
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption()).decode()


def encoded(key, text='Künstliches Token ä'):
    aes = AESGCM.generate_key(256)
    iv = os.urandom(12)
    wrapped = key.public_key().encrypt(aes, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),
                                                       algorithm=hashes.SHA256(), label=None))
    return 'v1.' + '.'.join(base64.urlsafe_b64encode(x).rstrip(b'=').decode()
                            for x in (wrapped, iv, AESGCM(aes).encrypt(iv, text.encode(), None)))


def test_token_wird_geoeffnet_ohne_dateien_oder_ausgaben(key, capsys):
    from scraper.google_token import oeffne
    assert oeffne(encoded(key), pem(key)) == 'Künstliches Token ä'
    assert oeffne(encoded(key, 'x'), pem(key)) == 'x'
    assert capsys.readouterr() == ('', '')


@pytest.mark.parametrize('teil', [1, 2, 3])
def test_manipulation_wird_abgewiesen(key, teil):
    from scraper.google_token import oeffne
    parts = encoded(key).split('.')
    data = bytearray(base64.urlsafe_b64decode(parts[teil] + '==='))
    data[0] ^= 1
    parts[teil] = base64.urlsafe_b64encode(data).rstrip(b'=').decode()
    with pytest.raises(ValueError, match='Ungültiges Google-Token'):
        oeffne('.'.join(parts), pem(key))


@pytest.mark.parametrize('text', ['', 'v2.a.b.c', 'v1.a.b.c', 'v1.a.b.c.extra', 'v1.' + 'x' * 33000])
def test_unbekannte_version_und_ungueltige_groessen(key, text):
    from scraper.google_token import oeffne
    with pytest.raises(ValueError):
        oeffne(text, pem(key))


def test_falscher_schluessel_und_tokenlimit(key):
    from scraper.google_token import oeffne
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(ValueError):
        oeffne(encoded(key), pem(other))
    with pytest.raises(ValueError):
        oeffne(encoded(key, 'x' * 16385), pem(key))


def test_typescript_sprachgrenze_falls_fixture_bereitgestellt():
    from scraper.google_token import oeffne
    name = os.environ.get('GOOGLE_TEST_INTEROP')
    if not name:
        pytest.skip('Temporäre TS-Sprachgrenzen-Fixture separat erzeugen')
    data = json.loads(Path(name).read_text(encoding='utf-8'))
    assert oeffne(data['chiffrat'], data['privateKeyPem']) == data['text']
