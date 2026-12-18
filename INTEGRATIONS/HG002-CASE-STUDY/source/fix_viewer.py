import yaml
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).parent

with open(ROOT / "HG002-comparison.yaml") as f:
    source = yaml.safe_load(f)

def cloud_url(path):
    if path.startswith("gs://"):
        return "https://storage.googleapis.com/" + path[5:]
    return path

tracks = []
seen = set()

for name, item in source["tracks"].items():
    kind = item["type"]
    path = item.get("path")

    if not path:
        continue

    url = cloud_url(path)

    # Remove duplicate alignments.
    identity = (kind, url)
    if identity in seen:
        print("Removed duplicate:", name)
        continue
    seen.add(identity)

    if kind == "bam":
        tracks.append({
            "name": name,
            "type": "alignment",
            "format": "bam",
            "url": url,
            "indexURL": url + ".bai",
            "showCoverage": True,
            "showMismatches": True,
            "height": 280
        })

    elif kind == "vcf":
        tracks.append({
            "name": name,
            "type": "variant",
            "format": "vcf",
            "url": url,
            "indexURL": url + ".tbi"
        })

    elif kind == "bed":
        fmt = "bigbed" if path.lower().endswith(".bb") else "bed"
        tracks.append({
            "name": name,
            "type": "annotation",
            "format": fmt,
            "url": url
        })

reference = cloud_url(source["reference"])

config = {
    "reference": {
        "id": "GRCh38",
        "name": "GRCh38 Reference",
        "fastaURL": reference,
        "indexURL": reference + ".fai"
    },
    "locus": source["meta"]["region"],
    "tracks": tracks
}

with open(ROOT / "config.json", "w") as f:
    json.dump(config, f, indent=2)

print("\nCONFIGURATION UPDATED")
print("Display tracks:", len(tracks))
for t in tracks:
    print(t["name"], "=>", t["format"])

# Test remote object availability.
checks = [
    ("Reference FASTA", reference),
    ("Reference index", reference + ".fai")
]

for t in tracks:
    checks.append((t["name"], t["url"]))
    if "indexURL" in t:
        checks.append((t["name"] + " index", t["indexURL"]))

print("\nREMOTE DATA CHECKS")

for name, url in checks:
    try:
        req = Request(
            url,
            headers={"Range": "bytes=0-0"},
            method="GET"
        )
        with urlopen(req, timeout=15) as response:
            response.read(1)
            print("OK", response.status, name)
    except HTTPError as e:
        print("HTTP ERROR", e.code, name)
    except (URLError, TimeoutError, OSError) as e:
        print("UNAVAILABLE", name, str(e)[:120])
