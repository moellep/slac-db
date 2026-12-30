"""Dev device database from YAML files

Dev devices are for simulators and tests: they are not in Oracle or the
directory service, so they live in their own database, never merged into
the production one. Select it with ``slac_db.device.use_db("dev")``.

A dev device file::

    beampaths:
      DEV_BEAM_PATH: [DEV_AREA]
    devices:
      DEV_MAGNET:
        area: DEV_AREA
        device_type: QUAD
        cs_name: TEST:MAGNET
        meta:
          l_eff: 0.108
        accessors:
          bdes: {cs_address: "TEST:MAGNET:BDES", py_type: float}

``beampaths`` is optional. ``meta`` values are floats or strings.
``ca_only`` defaults to false.
"""

import getpass
import hashlib
import os
import re
import tempfile
from pathlib import Path

import yaml
from pykern.pkcollections import PKDict

import slac_db.config
import slac_db.device

DEFAULT_YAML = slac_db.config.package_data().joinpath("dev_devices.yaml")

_ACCESSOR_KEYS = frozenset(("ca_only", "cs_address", "py_type"))
_DEVICE_KEYS = frozenset(("accessors", "area", "cs_name", "device_type", "meta"))
_FILE_KEYS = frozenset(("beampaths", "devices"))
_ACCESSOR_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")


def cached_db(paths=()):
    """Dev database for `DEFAULT_YAML` and ``paths``, built if needed

    The database is named by a hash of the files and this builder, so it
    is rebuilt when any of them change.

    Args:
        paths (Iterable): dev device YAML files
    Returns:
        Path: database file
    """
    p = _paths(paths)
    h = hashlib.sha256()
    for f in (Path(__file__), Path(slac_db.device.__file__)) + p:
        h.update(str(f).encode() + b"\0" + f.read_bytes() + b"\0")
    rv = _cache_dir().joinpath(f"dev-{h.hexdigest()[:16]}.sqlite3")
    if not rv.exists():
        to_dev_db(paths, rv)
    return rv


def to_dev_db(paths, location):
    """Build a dev database from `DEFAULT_YAML` and ``paths``

    Writes to a temporary file and renames it, so processes that build the
    same database at once do not see a partial one.

    Args:
        paths (Iterable): dev device YAML files
        location (str or Path): database file to write
    """
    location = Path(location)
    p = _Parser(_paths(paths))
    location.parent.mkdir(parents=True, exist_ok=True)
    t = location.with_name(f"{location.name}-{os.getpid()}.tmp")
    try:
        slac_db.device.recreate(p, t)
        os.replace(t, location)
    finally:
        t.unlink(missing_ok=True)


class _Parser(PKDict):
    """Rows for each device db table from dev device files"""

    def __init__(self, paths):
        super().__init__(
            accessor_meta=[],
            area_map=[],
            devices=[],
            device_meta=[],
            device_meta_float=[],
            device_meta_string=[],
        )
        self._files = PKDict()
        for p in paths:
            self._file(p)
        # files may share areas and beampaths
        self.area_map = [
            PKDict(area=a, beampath=b)
            for a, b in sorted({(m.area, m.beampath) for m in self.area_map})
        ]
        a = {d.area for d in self.devices} | {m.area for m in self.area_map}
        self.areas = [PKDict(area=x) for x in sorted(a)]
        # accessors may share an address
        self.address_meta = [
            PKDict(device_name=d, cs_address=c)
            for d, c in sorted(
                {(x.device_name, x.cs_address) for x in self.accessor_meta}
            )
        ]

    def _accessor(self, path, device_name, accessor_name, meta):
        e = f"{path} device={device_name} accessor={accessor_name}"
        if not _ACCESSOR_RE.search(accessor_name):
            raise ValueError(f"{e}: name must be lower case identifier")
        if not isinstance(meta, dict):
            raise ValueError(f"{e}: must be a map")
        _keys(meta, _ACCESSOR_KEYS, e)
        if not isinstance(meta.get("cs_address"), str):
            raise ValueError(f"{e}: cs_address must be a string")
        if meta.get("py_type") not in slac_db.device._PY_TYPES:
            raise ValueError(
                f"{e}: py_type={meta.get('py_type')} must be one of"
                + f" {sorted(slac_db.device._PY_TYPES)}"
            )
        rv = PKDict(
            device_name=device_name,
            accessor_name=accessor_name,
            cs_address=meta["cs_address"],
            py_type=meta["py_type"],
        )
        if not isinstance(v := meta.get("ca_only", False), bool):
            raise ValueError(f"{e}: ca_only={v} must be true or false")
        rv.ca_only = v
        return rv

    def _device(self, path, name, meta):
        e = f"{path} device={name}"
        if not isinstance(name, str) or not _NAME_RE.search(name):
            raise ValueError(f"{e}: name must be upper case identifier")
        if name in self._files:
            raise ValueError(f"{e}: also defined in {self._files[name]}")
        self._files[name] = path
        if not isinstance(meta, dict):
            raise ValueError(f"{e}: must be a map")
        _keys(meta, _DEVICE_KEYS, e, required=_DEVICE_KEYS - {"meta"})
        for k in "area", "cs_name", "device_type":
            if not isinstance(meta[k], str):
                raise ValueError(f"{e}: {k} must be a string")
        self.devices.append(
            PKDict(
                device_name=name,
                area=meta["area"],
                device_type=meta["device_type"],
                cs_name=meta["cs_name"],
                is_active=True,
            )
        )
        for k, v in (meta.get("meta") or {}).items():
            if isinstance(v, bool) or not isinstance(v, (int, float, str)):
                raise ValueError(f"{e} meta={k}: value={v} must be float or string")
            t = "string" if isinstance(v, str) else "float"
            self.device_meta.append(
                PKDict(device_name=name, device_meta_name=k, meta_type=t)
            )
            self[f"device_meta_{t}"].append(
                PKDict(
                    device_name=name,
                    device_meta_name=k,
                    meta_value=v if t == "string" else float(v),
                )
            )
        if not isinstance(meta["accessors"], dict) or not meta["accessors"]:
            raise ValueError(f"{e}: accessors must be a non-empty map")
        self.accessor_meta.extend(
            self._accessor(path, name, k, v) for k, v in meta["accessors"].items()
        )

    def _file(self, path):
        with open(path) as f:
            y = yaml.safe_load(f) or {}
        if not isinstance(y, dict):
            raise ValueError(f"{path}: must be a map")
        _keys(y, _FILE_KEYS, str(path))
        for b, areas in (y.get("beampaths") or {}).items():
            if not isinstance(areas, list) or not all(
                isinstance(a, str) for a in areas
            ):
                raise ValueError(f"{path} beampath={b}: must be a list of areas")
            self.area_map.extend(PKDict(area=a, beampath=b) for a in areas)
        for k, v in (y.get("devices") or {}).items():
            self._device(path, k, v)


def _cache_dir():
    return Path(tempfile.gettempdir()).joinpath(f"slac_db-{getpass.getuser()}")


def _keys(value, allowed, error, required=frozenset()):
    if x := set(value) - allowed:
        raise ValueError(f"{error}: unknown keys={sorted(x)} allowed={sorted(allowed)}")
    if x := required - set(value):
        raise ValueError(f"{error}: missing keys={sorted(x)}")


def _paths(paths):
    rv = [DEFAULT_YAML.resolve()]
    for p in paths:
        p = Path(p).resolve()
        if p not in rv:
            rv.append(p)
    return tuple(rv)
