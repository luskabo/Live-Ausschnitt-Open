"""Issue a device-local HTTPS server certificate; never persist the CA key."""
from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID


def issue_local_certificate(ip, directory):
    addr = IPv4Address(ip)
    if not addr.is_private or addr.is_loopback or addr.is_unspecified:
        raise ValueError('Private IPv4-Adresse erforderlich.')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = [directory / name for name in ('cert.pem', 'key.pem', 'Live-Ausschnitt-CA.cer')]
    if any(p.exists() for p in paths):
        raise FileExistsError('Zertifikatdateien existieren bereits. Sichere oder entferne sie bewusst im TLS-Ordner, bevor du neue erzeugst.')
    now = datetime.now(timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, f'Live-Ausschnitt lokale CA {ip}')])
    ca = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name)
          .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
          .not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=400))
          .add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True)
          .add_extension(x509.KeyUsage(digital_signature=False,content_commitment=False,key_encipherment=False,data_encipherment=False,key_agreement=False,key_cert_sign=True,crl_sign=True,encipher_only=False,decipher_only=False),critical=True)
          .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()),critical=False)
          .sign(ca_key,hashes.SHA256()))
    key = rsa.generate_private_key(public_exponent=65537,key_size=2048)
    cert = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,ip)]))
            .issuer_name(ca_name).public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now-timedelta(days=1)).not_valid_after(now+timedelta(days=365))
            .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(addr)]),critical=False)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
            .add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,key_encipherment=True,data_encipherment=False,key_agreement=False,key_cert_sign=False,crl_sign=False,encipher_only=False,decipher_only=False),critical=True)
            .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()),critical=False)
            .sign(ca_key,hashes.SHA256()))
    # The CA private key is never written to disk. A new CA is required for renewal.
    del ca_key
    import os
    contents = [cert.public_bytes(serialization.Encoding.PEM),key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()),ca.public_bytes(serialization.Encoding.DER)]
    created=[]
    try:
        for p,data in zip(paths,contents):
            fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            created.append(p)
            with os.fdopen(fd,'wb') as f: f.write(data)
    except Exception:
        for p in created: p.unlink(missing_ok=True)
        raise
    return paths[2], ca.fingerprint(hashes.SHA256()).hex(':').upper()


def validate_certificate(ip, cert_path):
    """Fail early if the saved server certificate does not cover this IP or is expired."""
    cert = x509.load_pem_x509_certificate(Path(cert_path).read_bytes())
    now = datetime.now(timezone.utc)
    if not cert.not_valid_before_utc <= now <= cert.not_valid_after_utc:
        raise ValueError('Das HTTPS-Zertifikat ist abgelaufen oder noch nicht gültig. Bitte Zertifikat erneuern.')
    try:
        names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        addresses = names.get_values_for_type(x509.IPAddress)
    except x509.ExtensionNotFound:
        addresses = []
    if IPv4Address(ip) not in addresses:
        raise ValueError('Das HTTPS-Zertifikat gilt nicht für die aktuelle IP. Bitte ursprüngliche IP verwenden oder neues Zertifikat einrichten.')
