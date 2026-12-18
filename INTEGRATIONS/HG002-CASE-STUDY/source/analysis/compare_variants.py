#!/usr/bin/env python3

import argparse
import csv
import gzip
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

def open_vcf(path):
    if str(path).endswith((".gz", ".bgz")):
        return gzip.open(path, "rt")
    return open(path, "rt")

def parse_region(region):
    chrom, coords = region.split(":")
    start, end = map(int, coords.replace(",", "").split("-"))
    return chrom, start, end

def load_variants(path, region):
    chrom, start, end = parse_region(region)
    variants = set()
    scanned = 0
    skipped = Counter()

    with open_vcf(path) as f:
        for line in f:
            if line.startswith("#"):
                continue

            fields = line.rstrip().split("\t")
            if len(fields) < 8:
                skipped["malformed"] += 1
                continue

            c, pos, _, ref, alt, qual, filt = fields[:7]
            pos = int(pos)

            if c != chrom or not start <= pos <= end:
                continue

            scanned += 1

            if filt not in ("PASS", "."):
                skipped["filter"] += 1
                continue

            # Ignore reference and symbolic alleles.
            for allele in alt.split(","):
                if allele == "." or allele.startswith("<"):
                    continue

                variants.add((c, pos, ref, allele))

    return variants, scanned, dict(skipped)

def metrics(calls, truth):
    tp = calls & truth
    fp = calls - truth
    fn = truth - calls

    precision = len(tp) / len(calls) if calls else 0
    recall = len(tp) / len(truth) if truth else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    return {
        "TP": len(tp),
        "FP": len(fp),
        "FN": len(fn),
        "precision": precision,
        "recall": recall,
        "F1": f1,
        "call_variants": len(calls),
        "truth_variants": len(truth),
        "matched": sorted(tp),
        "false_positives": sorted(fp),
        "false_negatives": sorted(fn)
    }

def main():
    parser = argparse.ArgumentParser(
        description="HG002 regional variant comparison"
    )
    parser.add_argument("--truth", required=True)
    parser.add_argument("--pacbio", required=True)
    parser.add_argument("--novaseq", required=True)
    parser.add_argument(
        "--region",
        default="chr20:10002130-10002360"
    )
    args = parser.parse_args()

    RESULTS.mkdir(exist_ok=True)

    inputs = {
        "GIAB truth": args.truth,
        "PacBio": args.pacbio,
        "NovaSeq": args.novaseq
    }

    for name, path in inputs.items():
        if not Path(path).is_file():
            raise SystemExit(f"Missing {name} VCF: {path}")

    truth, truth_scanned, truth_skipped = load_variants(
        args.truth, args.region
    )

    report = {
        "project": "HG002",
        "region": args.region,
        "comparison_method": "Exact chromosome-position-reference-alternate allele",
        "normalization": "Not performed; inputs must be normalized",
        "truth": {
            "scanned": truth_scanned,
            "accepted": len(truth),
            "skipped": truth_skipped
        },
        "results": {}
    }

    for name, path in [
        ("PacBio HiFi", args.pacbio),
        ("NovaSeq 35x", args.novaseq)
    ]:
        calls, scanned, skipped = load_variants(
            path, args.region
        )

        result = metrics(calls, truth)
        result["scanned"] = scanned
        result["skipped"] = skipped

        # Save allele-level differences.
        for category in (
            "matched", "false_positives", "false_negatives"
        ):
            result[category] = [
                {
                    "chrom": v[0],
                    "pos": v[1],
                    "ref": v[2],
                    "alt": v[3]
                }
                for v in result[category]
            ]

        report["results"][name] = result

    output = RESULTS / "HG002-comparison.json"
    output.write_text(json.dumps(report, indent=2))

    with open(RESULTS / "HG002-summary.csv", "w") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Technology", "TP", "FP", "FN",
            "Precision", "Recall", "F1"
        ])

        for name, result in report["results"].items():
            writer.writerow([
                name,
                result["TP"],
                result["FP"],
                result["FN"],
                round(result["precision"], 6),
                round(result["recall"], 6),
                round(result["F1"], 6)
            ])

    print("\n===== HG002 VARIANT COMPARISON =====")
    print("Region:", args.region)
    print("Truth alleles:", len(truth))

    for name, result in report["results"].items():
        print("\n", name)
        for key in ("TP", "FP", "FN", "precision", "recall", "F1"):
            print(f"{key}: {result[key]}")

    print("\nReports saved:")
    print(output)
    print(RESULTS / "HG002-summary.csv")

if __name__ == "__main__":
    main()
