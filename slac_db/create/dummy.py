import slac_db.config
import slac_db.device
from pykern.pkcollections import PKDict


def to_dummy_db():
    """Recreate device db."""
    slac_db.device._db_path = slac_db.config.package_data().joinpath("dummy.sqlite3")
    p = _Parser()
    slac_db.device.recreate(p)


class _Parser(PKDict):
    """DEV_CAMERA (13SIM1:cam1) and DEV_MAGNET (TEST:MAGNET)"""

    def __init__(self):
        def _accessors(name, accessors):
            for x in accessors:
                yield PKDict(
                    zip(
                        (
                            "device_name",
                            "accessor_name",
                            "cs_address",
                            "py_type",
                            "ca_only",
                        ),
                        # ca_only defaults to False
                        (name,) + x + (False,) * (4 - len(x)),
                    ),
                )

        def _device(name, device_type, cs_name, meta, accessors):
            self.devices.append(
                PKDict(
                    device_name=name,
                    area="DEV_AREA",
                    device_type=device_type,
                    cs_name=cs_name,
                    is_active=True,
                )
            )
            for k, v in meta.items():
                self.device_meta_float.append(
                    PKDict(device_name=name, device_meta_name=k, meta_value=v)
                )
                self.device_meta.append(
                    PKDict(device_name=name, device_meta_name=k, meta_type="float")
                )
            self.accessor_meta.extend(_accessors(name, accessors))

        self.area_map = [PKDict(area="DEV_AREA", beampath="DEV_BEAM_PATH")]
        self.areas = [PKDict(area=m.area) for m in self.area_map]
        self.accessor_meta = []
        self.devices = []
        self.device_meta = []
        self.device_meta_float = []
        self.device_meta_string = None
        _device(
            "DEV_CAMERA",
            "PROF",
            "13SIM1",
            PKDict(sum_l_meters="0.614"),
            (
                ("acquire", "13SIM1:cam1:Acquire", "int"),
                ("image", "13SIM1:image1:ArrayData", "numpy.ndarray"),
                ("n_bits", "13SIM1:cam1:N_OF_BITS", "int"),
                ("n_col", "13SIM1:cam1:SizeX", "int"),
                ("n_row", "13SIM1:cam1:SizeY", "int"),
                # screen accessors (slac_devices.element.screen.Screen)
                ("orient_x", "13SIM1:X_ORIENT", "int"),
                ("orient_y", "13SIM1:Y_ORIENT", "int"),
                ("ref_rate", "13SIM1:cam1:ArrayRate_RBV", "int"),
                # ca_only
                ("ref_rate_vme", "13SIM1:FRAME_RATE", "int", True),
                ("resolution", "13SIM1:RESOLUTION", "int"),
                ("sys_type", "13SIM1:SYS_TYPE", "int"),
            ),
        )
        # magnet accessors (slac_devices.element.magnet.Magnet)
        _device(
            "DEV_MAGNET",
            "QUAD",
            "TEST:MAGNET",
            PKDict(l_eff="0.108", sum_l_meters="1.5"),
            tuple(
                (n.lower(), "TEST:MAGNET:" + n, "int" if n == "CTRL" else "float")
                for n in ("BACT", "BCON", "BCTRL", "BDES", "BMAX", "BMIN", "CTRL")
            ),
        )
        self.address_meta = self.accessor_meta
