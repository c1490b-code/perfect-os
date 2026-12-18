import yaml
import json
from pathlib import Path

ROOT = Path(__file__).parent
SOURCE = ROOT / "HG002-comparison.yaml"

def remote_url(path):
    if path.startswith("gs://"):
        return "https://storage.googleapis.com/" + path[5:]
    return path

with SOURCE.open() as f:
    data = yaml.safe_load(f)

tracks = data["tracks"]
output = []

for name, track in tracks.items():
    kind = track["type"]

    # Coverage is displayed through its parent alignment.
    if kind == "coverage":
        continue

    path = track.get("path")
    if not path:
        continue

    url = remote_url(path)

    if kind == "bam":
        output.append({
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
        output.append({
            "name": name,
            "type": "variant",
            "format": "vcf",
            "url": url,
            "indexURL": url + ".tbi"
        })

    elif kind == "bed":
        output.append({
            "name": name,
            "type": "annotation",
            "format": "bed",
            "url": url
        })

    if kind == "bigbed":
        output.append({
            "name": name,
            "type": "annotation",
            "format": "bigbed",
            "url": url
        })

reference = remote_url(data["reference"])

config = {
    "reference": {
        "id": "GRCh38",
        "name": "GRCh38 Reference",
        "fastaURL": reference,
        "indexURL": reference + ".fai"
    },
    "locus": data["meta"]["region"],
    "tracks": output
}

(ROOT / "config.json").write_text(
    json.dumps(config, indent=2)
)

html = r'''<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>HG002 Genomic Viewer</title>
<script src="https://cdn.jsdelivr.net/npm/igv@latest/dist/igv.min.js"></script>
<style>
body {
  margin:0;
  background:#101722;
  color:#e8edf5;
  font-family:Arial,sans-serif;
}
header {
  padding:15px;
  background:#19283a;
}
h2 {margin:0 0 8px}
#status {color:#9cc9ff;font-size:13px}
.controls {
  display:flex;
  gap:8px;
  padding:12px;
  flex-wrap:wrap;
}
input,button {
  padding:11px;
  border-radius:7px;
  border:1px solid #53657b;
  background:#25374d;
  color:white;
}
#locus {flex:1;min-width:180px}
button {cursor:pointer}
#igv {
  background:white;
  color:black;
  min-height:650px;
  margin:8px;
}
footer {padding:15px;color:#aab8c8}
</style>
</head>
<body>
<header>
<h2>HG002 Genomic Viewer</h2>
<div>PacBio HiFi · NovaSeq · GIAB T2T-Q100</div>
<div id="status">Loading configuration...</div>
</header>

<div class="controls">
<input id="locus" value="chr20:10002130-10002360">
<button onclick="goToRegion()">Go to region</button>
<button onclick="resetRegion()">Reset</button>
</div>

<div id="igv"></div>
<footer>
PERFECT-OS compatible genomic research workspace.
Data is streamed from the configured remote sources.
</footer>

<script>
let browser;

async function start() {
  try {
    const response = await fetch("/config.json");
    if (!response.ok) throw new Error("Cannot load config.json");

    const config = await response.json();

    browser = await igv.createBrowser(
      document.getElementById("igv"),
      {
        reference: config.reference,
        locus: config.locus,
        tracks: config.tracks,
        showNavigation: true,
        showRuler: true,
        showIdeogram: true
      }
    );

    document.getElementById("status").textContent =
      "Viewer initialized · " + config.tracks.length +
      " display tracks · " + config.locus;

  } catch (error) {
    document.getElementById("status").textContent =
      "Viewer error: " + error.message;
    console.error(error);
  }
}

function goToRegion() {
  const value = document.getElementById("locus").value.trim();
  if (browser && value) browser.search(value);
}

function resetRegion() {
  document.getElementById("locus").value =
    "chr20:10002130-10002360";
  goToRegion();
}

start();
</script>
</body>
</html>
'''

(ROOT / "index.html").write_text(html)

print("HG002 VIEWER BUILT")
print("Display tracks:", len(output))
print("Reference:", reference)
print("Region:", config["locus"])
print("Files: index.html, config.json")
