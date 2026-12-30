import slac_db.create.dev
import slac_db.create.device
import slac_db.create.lcls_elements
import slac_db.create.meme_names


def dev_db(paths=(), location=None):
    """Build a dev device database (see `slac_db.create.dev`)

    Args:
        paths (Iterable): dev device YAML files in addition to the default
        location (str or Path): database to write [cached database]
    Returns:
        Path: database file
    """
    if location is None:
        return slac_db.create.dev.cached_db(paths)
    slac_db.create.dev.to_dev_db(paths, location)
    return location


def device_db():
    slac_db.create.device.to_device_db()


def directory_service_db():
    slac_db.create.meme_names.to_directory_service_db()


def oracle_db(csv_source=None):
    slac_db.create.lcls_elements.to_oracle_db(csv_source)
