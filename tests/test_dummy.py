import pytest


@pytest.fixture
def reset_db():
    import slac_db.device
    import slac_db.create
    prod_path = slac_db.device._db_path
    slac_db.device._meta = None
    slac_db.create.dummy_db()
    yield
    slac_db.device._meta = None
    slac_db.device._db_path = prod_path


def test_dev_cameras(reset_db):
    import slac_db.device
    import numpy

    slac_db.device._meta = None

    assert slac_db.device.get_all_areas() == ["DEV_AREA"]
    assert slac_db.device.build_device("DEV_CAMERA") == {
        'device_name': 'DEV_CAMERA',
        'area': 'DEV_AREA',
        'device_type': 'PROF',
        'cs_name': '13SIM1',
        'is_active': True,
        'sum_l_meters': 0.614,
        'accessor': {
            'acquire': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'acquire',
                'py_type': int,
                'cs_address': '13SIM1:cam1:Acquire',
                'ca_only': False,
            },
            'image': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'image',
                'py_type': numpy.ndarray,
                'cs_address': '13SIM1:image1:ArrayData',
                'ca_only': False,
            },
            'n_bits': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'n_bits',
                'py_type': int,
                'cs_address': '13SIM1:cam1:N_OF_BITS',
                'ca_only': False,
            },
            'n_col': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'n_col',
                'py_type': int,
                'cs_address': '13SIM1:cam1:SizeX',
                'ca_only': False,
            },
            'n_row': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'n_row',
                'py_type': int,
                'cs_address': '13SIM1:cam1:SizeY',
                'ca_only': False,
            },
            'orient_x': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'orient_x',
                'py_type': int,
                'cs_address': '13SIM1:X_ORIENT',
                'ca_only': False,
            },
            'orient_y': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'orient_y',
                'py_type': int,
                'cs_address': '13SIM1:Y_ORIENT',
                'ca_only': False,
            },
            'ref_rate': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'ref_rate',
                'py_type': int,
                'cs_address': '13SIM1:cam1:ArrayRate_RBV',
                'ca_only': False,
            },
            'ref_rate_vme': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'ref_rate_vme',
                'py_type': int,
                'cs_address': '13SIM1:FRAME_RATE',
                'ca_only': True,
            },
            'resolution': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'resolution',
                'py_type': int,
                'cs_address': '13SIM1:RESOLUTION',
                'ca_only': False,
            },
            'sys_type': {
                'device_name': 'DEV_CAMERA',
                'accessor_name': 'sys_type',
                'py_type': int,
                'cs_address': '13SIM1:SYS_TYPE',
                'ca_only': False,
            },
        },
    }
    m = slac_db.device.build_device("DEV_MAGNET")
    assert m.l_eff == 0.108
    assert m.accessor.ctrl.py_type == int
    assert m.accessor.bdes.cs_address == "TEST:MAGNET:BDES"
    assert sorted(m.accessor) == [
        "bact",
        "bcon",
        "bctrl",
        "bdes",
        "bmax",
        "bmin",
        "ctrl",
    ]
    slac_db.device._meta = None

