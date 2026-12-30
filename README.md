# slac-db
Python tools for grabbing accelerator device names and info from the exisiting infrastructure database. 
See doc pages (they are a work in progress) here: https://github.com/slaclab/slac-tools-doc.

## Databases

`slac_db.device.use_db(location)` selects the device database for the process:

- `None` (the default): the production database, `slac_db/package_data/device.sqlite3`
- `"dev"`: a dev database of simulated and test devices (below)
- anything else: the path to a database file

### Dev devices

Dev devices are defined in YAML, so simulators and tests need neither Oracle
nor the directory service. The dev database always includes
`slac_db/package_data/dev_devices.yaml` (`DEV_CAMERA` and `DEV_MAGNET`).
Clients add their own files with `use_db("dev", dev_devices=[...])`.
A device may only be defined once. The format is in `slac_db/create/dev.py`.

The database is built on first use and cached in the temporary directory,
named by a hash of its files, so it is rebuilt whenever one changes.
