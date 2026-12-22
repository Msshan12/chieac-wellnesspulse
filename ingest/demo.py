from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from .header_mapper import suggest_mapping
from .pipeline import prepare
from .readers import read_upload

DEMO = Path(__file__).resolve().parents[1] / "data/synthetic/demo.zip"


def read_demo_table(name):
    with ZipFile(DEMO) as archive:
        upload = BytesIO(archive.read(name))
    upload.name = name
    return read_upload(upload)


def load_demo():
    visits = read_demo_table("visits.csv")
    members = read_demo_table("clients.csv")
    return prepare(visits, suggest_mapping(visits), members, suggest_mapping(members))
