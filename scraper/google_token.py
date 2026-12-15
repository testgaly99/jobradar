"""Google-Refresh-Token nur im privaten Hintergrundlauf öffnen, niemals protokollieren."""
import base64
import re

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def oeffne(chiffrat: str, private_key_pem: str) -> str:
    try:
        if not isinstance(chiffrat, str) or not 1 <= len(chiffrat) <= 32768:
            raise ValueError()
        parts = chiffrat.split('.')
        if len(parts) != 4 or parts[0] != 'v1':
            raise ValueError()
        data = []
        for part in parts[1:]:
            if not re.fullmatch(r'[A-Za-z0-9_-]+', part):
                raise ValueError()
            raw = base64.b64decode(part + '=' * (-len(part) % 4), altchars=b'-_', validate=True)
            if base64.urlsafe_b64encode(raw).rstrip(b'=').decode() != part:
                raise ValueError()
            data.append(raw)
        wrapped, iv, encrypted = data
        if len(wrapped) != 384 or len(iv) != 12 or not 17 <= len(encrypted) <= 16400:
            raise ValueError()
        if not isinstance(private_key_pem, str) or len(private_key_pem) > 16384:
            raise ValueError()
        key = serialization.load_pem_private_key(private_key_pem.replace('\\n', '\n').encode(), password=None)
        if not isinstance(key, rsa.RSAPrivateKey) or key.key_size != 3072:
            raise ValueError()
        aes = key.decrypt(wrapped, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),
                                               algorithm=hashes.SHA256(), label=None))
        if len(aes) != 32:
            raise ValueError()
        text = AESGCM(aes).decrypt(iv, encrypted, None)
        if not 1 <= len(text) <= 16384:
            raise ValueError()
        return text.decode('utf-8')
    except Exception:
        # Kryptografie-Fehler dürfen weder Klartext noch Schlüsselmaterial enthalten.
        raise ValueError('Ungültiges Google-Token.') from None
