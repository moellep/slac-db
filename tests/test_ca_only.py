"""ca_only accessor flag (package_data/ca_only.yaml)"""

import pytest


def test_ca_only():
    import slac_db.device

    assert slac_db.device.build_device("PMT29150").accessor.qdcraw.ca_only
    assert slac_db.device.build_device("BPM28201").accessor.x.ca_only
    assert not slac_db.device.build_device("WS28144").accessor.motor_rbv.ca_only


def test_unmatched_pattern(monkeypatch, tmp_path):
    import slac_db.create.device
    from pykern.pkcollections import PKDict

    p = tmp_path.joinpath("ca_only.yaml")
    p.write_text('- pattern: "NO:SUCH:PV"\n  reason: test\n')
    monkeypatch.setattr(slac_db.create.device, "_CA_ONLY_YAML", p)
    a = [PKDict(cs_address="A:B:C:D")]
    with pytest.raises(ValueError, match="NO:SUCH:PV"):
        slac_db.create.device._Parser._set_ca_only(None, a)
    assert a[0].ca_only is False
