"""Lädt nur die geprüften Gewichte für Heron und TableFormer Accurate."""
from hashlib import sha256
from pathlib import Path
import sys
import urllib.request
import shutil

MODELLE = {
    ("docling-layout-heron", "8f39ad3c0b4c58e9c2d2c84a38465abf757272d8"): {
        "config.json": "fdea30805ce2f5666b147fca941dcdd27ad468e27d6ed21902207d3da056a97d",
        "model.safetensors": "00333a43451945aaf89db8ca9c0a17e75d1537c17db60fdb91aa95f4c7929e0c",
        "preprocessor_config.json": "cd38cd59999e7a95d68e487fbe5132df3d4e5c32a0836add57e6126ba0c4eaf1",
    },
    ("docling-models", "fc0f2d45e2218ea24bce5045f58a389aed16dc23"): {
        "config.json": "9c34024dc28ff47b75818f415e769809798c29bf9bde6f2ccc63a4acb62396d9",
        "model_artifacts/tableformer/accurate/tableformer_accurate.safetensors": "2a7d6c924b3cd12fb99a09280ca9c33a89c5d60b93253617d2e088c1a40374d9",
        "model_artifacts/tableformer/accurate/tm_config.json": "984e122ceb8ccf84d84c9d2882f6f2302a44b4f1e577babd6289892c36f3cffd",
    },
}


def laden(ziel):
    for (name, revision), dateien in MODELLE.items():
        for pfad, hashwert in dateien.items():
            datei = ziel / ("docling-project--" + name) / pfad
            if datei.is_file() and sha256(datei.read_bytes()).hexdigest() == hashwert:
                continue
            url = f"https://huggingface.co/docling-project/{name}/resolve/{revision}/{pfad}"
            print(name, pfad, flush=True)
            datei.parent.mkdir(parents=True, exist_ok=True)
            tmp = datei.with_suffix(".part")
            with urllib.request.urlopen(url, timeout=180) as antwort, tmp.open("wb") as out:
                shutil.copyfileobj(antwort, out)
            if sha256(tmp.read_bytes()).hexdigest() != hashwert:
                raise ValueError(f"Modell-Prüfsumme abweichend: {pfad}")
            tmp.replace(datei)


if __name__ == "__main__":
    laden(Path(sys.argv[1]))
