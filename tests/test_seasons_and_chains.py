import datetime as dt
import ssl

import certifi
import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import pkcs7
from cryptography.x509.oid import AuthorityInformationAccessOID as AIA, ExtendedKeyUsageOID, NameOID

import common as C
import events as EV


def test_season_pages_are_found_by_year(fake_http):
    eso = EV.listing({"name": "ESO", "url": "https://www.eso.org/", "seasons": ["https://www.eso.org/sci/meetings/{year}.html"], "href_filter": "/sci/meetings/"})
    assert ("2027-06-14", "2027-06-18") in [(e["start_date"], e["end_date"]) for e in eso] 
    assert ("2027-05-24", "2027-05-27") in [(e["start_date"], e["end_date"]) for e in eso] and len(eso) == 4        # the year is only in the address
    sx = EV.listing({"name": "Sexten", "url": "https://www.sexten-cfa.eu", "href_filter": "/event/",
                     "seasons": ["https://www.sexten-cfa.eu/events/winter{yy}{zz}/", "https://www.sexten-cfa.eu/events/summer-{year}/"]})
    assert [(e["title"][:13], e["start_date"], e["end_date"]) for e in sx][0] == ("Galaxy Groups", "2027-06-21", "2027-06-25")
    assert ("https://www.sexten-cfa.eu/events/winter2627/", None) in EV.season_urls({"seasons": ["https://www.sexten-cfa.eu/events/winter{yy}{zz}/"]})


def make(cn, issuer=None, ca=True, aia=None):
    key, now = ec.generate_private_key(ec.SECP256R1()), dt.datetime.now(dt.timezone.utc)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    by_cert, by_key = issuer or (None, key)
    b = (x509.CertificateBuilder().subject_name(name).issuer_name(by_cert.subject if by_cert else name).public_key(key.public_key())
         .serial_number(x509.random_serial_number()).not_valid_before(now - dt.timedelta(days=1)).not_valid_after(now + dt.timedelta(days=90))
         .add_extension(x509.BasicConstraints(ca=ca, path_length=None), True)
         .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(by_key.public_key()), False))
    if ca:
        b = b.add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False).add_extension(
            x509.KeyUsage(False, False, False, False, False, True, True, False, False), True)
    else:
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(cn)]), False).add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
    if aia:
        b = b.add_extension(x509.AuthorityInformationAccess([x509.AccessDescription(AIA.CA_ISSUERS, x509.UniformResourceIdentifier(aia))]), False)
    return b.sign(by_key, hashes.SHA256()), key


def test_missing_intermediate_is_fetched_but_must_lead_to_a_trusted_root(tmp_path, monkeypatch):
    pem = serialization.Encoding.PEM
    root = make("Test root")
    inter = make("Test intermediate", root)
    leaf = make("www.example.org", inter, ca=False, aia="http://ca.example.org/inter.crt")
    store = tmp_path / "roots.pem"
    store.write_bytes(root[0].public_bytes(pem))
    monkeypatch.setattr(certifi, "where", lambda: str(store))
    monkeypatch.setattr(ssl, "get_server_certificate", lambda *a, **k: leaf[0].public_bytes(pem).decode())
    monkeypatch.setattr(C.HTTP, "get", lambda url, **k: type("R", (), {"content": inter[0].public_bytes(serialization.Encoding.DER)})())
    C._CHAINS.clear()
    assert open(C.repaired_bundle("www.example.org"), "rb").read().count(b"BEGIN CERTIFICATE") == 2
    C._CHAINS.clear()
    p7 = pkcs7.serialize_certificates([root[0], inter[0]], serialization.Encoding.DER)              # some authorities pack several together
    monkeypatch.setattr(C.HTTP, "get", lambda url, **k: type("R", (), {"content": p7})())
    assert open(C.repaired_bundle("www.example.org"), "rb").read().count(b"BEGIN CERTIFICATE") == 2
    C._CHAINS.clear()
    with pytest.raises(Exception):
        C.repaired_bundle("www.other.org")                       # right chain, wrong host
    store.write_bytes(make("Another root")[0].public_bytes(pem))
    with pytest.raises(Exception):
        C.repaired_bundle("www.example.org")                     # nobody we trust stands behind it
    C._CHAINS.clear()
