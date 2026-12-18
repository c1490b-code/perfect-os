# HG002 Case Study — PERFECT-OS 2.0

Native Termux genomic analysis integration for Android ARM64.

## Launch viewer

    ~/PERFECT-OS/bin/hg002 viewer

Open:

    http://127.0.0.1:8771/

## Check environment

    ~/PERFECT-OS/bin/hg002 status

## Compare local VCF callsets

    ~/PERFECT-OS/bin/hg002 compare \
      --truth truth.vcf.gz \
      --pacbio pacbio.vcf.gz \
      --novaseq novaseq.vcf.gz \
      --region chr20:10002130-10002360

All three VCF inputs must be available locally and normalized
consistently before interpreting concordance metrics.

## Stop viewer

    ~/PERFECT-OS/bin/hg002 stop

Original project remains at:

    ~/downloads/HG002-CASE-STUDY

The viewer retrieves remote reference and track data. Successful
HTTP access does not itself verify biological correctness.
