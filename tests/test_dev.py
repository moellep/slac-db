"""Dev device databases (slac_db.create.dev)"""

import pytest


@pytest.fixture
def dev_db(monkeypatch, tmp_path):
    """Dev database, cached in tmp_path"""
    import slac_db.create.dev
    import slac_db.device

    monkeypatch.setattr(slac_db.create.dev, "_cache_dir", lambda: tmp_path)
    slac_db.device.use_db("dev")
    yield tmp_path
    monkeypatch.undo()
    slac_db.device.use_db()


def test_cache(dev_db):
    import slac_db.create.dev
    import slac_db.device

    p = slac_db.device._device_db_location()
    assert p == str(slac_db.create.dev.cached_db())
    assert [x.name for x in dev_db.iterdir()] == [p.split("/")[-1]]
    f = _write(dev_db, "a.yaml", "D1")
    assert slac_db.create.dev.cached_db([f]) != slac_db.create.dev.cached_db()
    _write(dev_db, "a.yaml", "D2")
    slac_db.create.dev.cached_db([f])
    assert len(list(dev_db.glob("*.sqlite3"))) == 3


def test_client_devices(dev_db):
    import slac_db.device

    f = _write(dev_db, "a.yaml", "SIM_CAM")
    g = _write(dev_db, "b.yaml", "SIM_QUAD", area="SIM_AREA2", beampath="SIM_PATH")
    slac_db.device.use_db("dev", dev_devices=(f, g))
    assert sorted(slac_db.device.get_devices()) == [
        "DEV_CAMERA",
        "DEV_MAGNET",
        "SIM_CAM",
        "SIM_QUAD",
    ]
    assert slac_db.device.get_devices(beampath="SIM_PATH") == ["SIM_QUAD"]
    d = slac_db.device.build_device("SIM_CAM")
    assert d.device_type == "PROF"
    assert d.title == "sim camera"
    assert d.accessor.image.cs_address == "SIM:SIM_CAM:IMAGE"
    assert slac_db.device.get_all_addresses("SIM_CAM") == [
        "SIM:SIM_CAM:Acquire",
        "SIM:SIM_CAM:IMAGE",
    ]


def test_default_devices(dev_db):
    """build_device returns what package_data/dev_devices.yaml defines"""
    import slac_db.create.dev
    import slac_db.device
    import numpy
    import yaml

    y = yaml.safe_load(slac_db.create.dev.DEFAULT_YAML.read_text())["devices"]
    assert slac_db.device.get_all_areas() == ["DEV_AREA"]
    assert sorted(slac_db.device.get_devices()) == sorted(y)
    for n, e in y.items():
        d = slac_db.device.build_device(n)
        assert (d.area, d.device_type, d.cs_name, d.is_active) == (
            e["area"],
            e["device_type"],
            e["cs_name"],
            True,
        )
        assert {k: d[k] for k in e.get("meta", {})} == e.get("meta", {})
        assert sorted(d.accessor) == sorted(e["accessors"])
        for k, v in e["accessors"].items():
            a = d.accessor[k]
            assert (a.cs_address, _type_name(a.py_type), a.ca_only) == (
                v["cs_address"],
                v["py_type"],
                v.get("ca_only", False),
            )
    # py_type is the type, not its name
    assert slac_db.device.build_device("DEV_CAMERA").accessor.image.py_type is (
        numpy.ndarray
    )


@pytest.mark.parametrize(
    "text,match",
    (
        (
            "devices: {DEV_CAMERA: {area: A, device_type: T, cs_name: C, accessors: {x: {cs_address: X, py_type: int}}}}",
            "also defined",
        ),
        (
            "devices: {X1: {area: A, device_type: T, cs_name: C, accessors: {x: {cs_address: X, py_type: long}}}}",
            "py_type=long",
        ),
        (
            "devices: {X1: {area: A, device_type: T, cs_name: C, accessors: {x: {cs_address: X, py_type: int, ca_only: 1}}}}",
            "ca_only=1",
        ),
        (
            "devices: {X1: {area: A, device_type: T, cs_name: C, accessors: {x: {cs_address: X, py_type: int, write: true}}}}",
            "unknown keys=..write",
        ),
        (
            "devices: {X1: {area: A, device_type: T, accessors: {x: {cs_address: X, py_type: int}}}}",
            "missing keys=..cs_name",
        ),
        (
            "devices: {X1: {area: A, device_type: T, cs_name: C, accessors: {}}}",
            "non-empty",
        ),
        (
            "devices: {x1: {area: A, device_type: T, cs_name: C, accessors: {x: {cs_address: X, py_type: int}}}}",
            "upper case",
        ),
        ("devise: {}", "unknown keys"),
    ),
)
def test_errors(dev_db, text, match):
    import slac_db.create.dev

    p = dev_db.joinpath("bad.yaml")
    p.write_text(text)
    with pytest.raises(ValueError, match=match):
        slac_db.create.dev.cached_db([p])


def test_explicit_location(tmp_path):
    import slac_db.create
    import slac_db.device

    p = tmp_path.joinpath("x", "dev.sqlite3")
    assert slac_db.create.dev_db(location=p) == p
    try:
        slac_db.device.use_db(p)
        assert slac_db.device.get_all_areas() == ["DEV_AREA"]
    finally:
        slac_db.device.use_db()
    with pytest.raises(ValueError, match="requires location=dev"):
        slac_db.device.use_db(p, dev_devices=["a.yaml"])


def _write(dir_path, name, device, area="SIM_AREA", beampath=None):
    p = dir_path.joinpath(name)
    b = f"beampaths: {{{beampath}: [{area}]}}\n" if beampath else ""
    p.write_text(
        b
        + f"""devices:
  {device}:
    area: {area}
    device_type: PROF
    cs_name: SIM:{device}
    meta:
      sum_l_meters: 1.25
      title: sim camera
    accessors:
      acquire: {{cs_address: "SIM:{device}:Acquire", py_type: int}}
      image: {{cs_address: "SIM:{device}:IMAGE", py_type: numpy.ndarray}}
"""
    )
    return p


def _type_name(py_type):
    return (
        py_type.__name__
        if py_type.__module__ == "builtins"
        else f"{py_type.__module__}.{py_type.__name__}"
    )
