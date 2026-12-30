"""Reproduziert die Landesextraktion offline. Schreibt nur in einen temporären Ordner."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile


def pruefen():
    quelle = Path(__file__).resolve().parents[1] / "referenzen-nds"
    spec = importlib.util.spec_from_file_location("land", quelle / "tools/laden.py")
    land = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(land)
    quelle = quelle / "html"
    katalog = json.loads((quelle / "katalog.json").read_text())
    with tempfile.TemporaryDirectory() as d:
        land.ROOT = Path(d)
        for pdf in katalog["pdfs"].values():
            name = land.pdf_name(pdf["id"])
            src = quelle / name
            if not src.is_file() or sha256(src.read_bytes()).hexdigest() != pdf["sha256"]:
                raise ValueError(f"{name} fehlt oder weicht von der Prüfsumme ab")
            (land.ROOT / name).parent.mkdir(exist_ok=True)
            shutil.copyfile(src, land.ROOT / name)
            land.laden(pdf, offline=True)
        for dok in katalog["dokumente"]:
            land.schreiben(dok)
            pfad = dok["datei"]
            if (quelle / pfad).read_bytes() != (land.ROOT / pfad).read_bytes():
                raise ValueError(f"Abweichung bei {pfad}")
    print(len(katalog["pdfs"]), "PDFs,", sum(p["seiten"] for p in katalog["pdfs"].values()),
          "Seiten,", len(katalog["dokumente"]), "übereinstimmende Texte")


if __name__ == "__main__":
    pruefen()
