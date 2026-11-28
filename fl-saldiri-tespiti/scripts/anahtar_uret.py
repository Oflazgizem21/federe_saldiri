"""İstemci kimlik doğrulama anahtar çiftleri (ECDSA P-384, OpenSSH biçimi).

  keys/istemci1..4.{key,pub}   -> yetkili 4 istemci (açık anahtarları SuperLink'e kaydedilir)
  keys/istemci5.{key,pub}      -> KAYITSIZ 5. istemci (negatif test i)
  keys/sahte.key               -> (negatif test ii) istemci1'in kimliğini taşıyıp YANLIŞ özel anahtar
                                  kullanmak için; istemci1.pub ile eşleşmez

Özel anahtarlar (*.key) kaynak koda gömülmez, teslim edilmez (chmod 600).
Kullanım:  python scripts/anahtar_uret.py
"""
from pathlib import Path

from cryptography.hazmat.primitives import serialization as s
from cryptography.hazmat.primitives.asymmetric import ec

KEYS = Path(__file__).resolve().parents[1] / "keys"
KEYS.mkdir(exist_ok=True)


def uret(ad: str, pub: bool = True) -> None:
    k = ec.generate_private_key(ec.SECP384R1())
    kp = KEYS / f"{ad}.key"
    kp.write_bytes(k.private_bytes(s.Encoding.PEM, s.PrivateFormat.OpenSSH, s.NoEncryption()))
    kp.chmod(0o600)
    if pub:
        (KEYS / f"{ad}.pub").write_bytes(
            k.public_key().public_bytes(s.Encoding.OpenSSH, s.PublicFormat.OpenSSH) + b"\n")
    print("üretildi:", kp.name)


for i in range(1, 6):
    uret(f"istemci{i}")
uret("sahte", pub=False)
