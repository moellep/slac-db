"""Devices from supplemental_pvs.csv"""

import pytest


def test_clash(monkeypatch, tmp_path):
    _check_error(
        monkeypatch,
        tmp_path,
        "BYKIK,SYS0,SYSTEM,IOC:BSY0:MP01,rate_hxr,IOC:BSY0:MP01:BYKIK_RATE,int\n",
        "already an Oracle element",
    )


def test_devices():
    import slac_db.db_to_yaml
    import slac_db.device

    assert slac_db.device.get_devices(area="SYS0") == [
        "BLEM",
        "BSASYS",
        "BYKIKMPS",
        "EDEFSYS",
        "SYSSTATUS",
    ]
    d = slac_db.device.build_device("SYSSTATUS")
    assert d.area == "SYS0"
    assert d.device_type == "SYSTEM"
    assert d.accessor.time_of_day.cs_address == "SIOC:SYS0:AL00:TOD"
    assert d.accessor.time_of_day.py_type == str
    assert d.accessor.time_of_day.ca_only
    a = slac_db.device.build_device("EDEFSYS").accessor
    assert a.available.ca_only
    assert not a.reserve_name.ca_only
    assert slac_db.device.get_all_addresses("BLEM") == ["BLEM:SYS0:1:MAT_MODEL:CTRL"]
    assert "SYSSTATUS" not in slac_db.device.get_beampath("CU_HXR")
    assert not dict(slac_db.db_to_yaml._build_types("SYS0"))


def test_unknown_address(monkeypatch, tmp_path):
    _check_error(
        monkeypatch,
        tmp_path,
        "NEWDEV,SYS0,SYSTEM,NO:SUCH:PV,x,NO:SUCH:PV:X,int\n",
        "not in the directory service",
    )


def _check_error(monkeypatch, tmp_path, row, match):
    import slac_db.create.device
    from pykern.pkcollections import PKDict

    p = tmp_path.joinpath("supplemental_pvs.csv")
    p.write_text(
        "device_name,area,device_type,cs_name,accessor_name,cs_address,py_type\n" + row
    )
    monkeypatch.setattr(slac_db.create.device, "_SUPPLEMENTAL_CSV", p)
    x = PKDict(
        devices=[PKDict(device_name="BYKIK")],
        accessor_meta=[],
        address_meta=[],
        areas=[],
    )
    with pytest.raises(ValueError, match=match):
        slac_db.create.device._Parser._add_supplemental(x)
