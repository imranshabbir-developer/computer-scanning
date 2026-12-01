from ddp.connectors.ftp import FtpConnector
from ddp.connectors.registry import get_connector, supported_source_types


def test_phase1_source_types_registered():
    types = set(supported_source_types())
    expected = {
        "local",
        "agent",
        "mfp_drop",
        "mounted_share",
        "smb",
        "nfs",
        "sftp",
        "ftp",
    }
    assert expected.issubset(types)


def test_ftp_requires_fields():
    result = FtpConnector().validate({"host": "127.0.0.1"})
    assert result.ok is False
    assert "missing" in result.message


def test_local_aliases_resolve():
    assert get_connector("mfp_drop").source_type == "mfp_drop"
    assert get_connector("agent").source_type == "agent"
    assert get_connector("smb").source_type == "mounted_share"
