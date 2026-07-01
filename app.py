"""
VCF Variant Viewer - Flask backend.

Accepts an uploaded VCF file (plain .vcf or gzip-compressed .vcf.gz),
parses the variant records, and returns Chromosome, Position, Reference
allele and Alternative allele for display in a table.
"""

import gzip
import io
import os

from flask import Flask, render_template, request

app = Flask(__name__)

# Limit uploads to 50 MB to avoid exhausting memory on huge files.
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

ALLOWED_EXTENSIONS = (".vcf", ".vcf.gz", ".gz")

# The 8 mandatory columns of a VCF record (VCF spec v4.x).
REQUIRED_COLUMNS = ["#CHROM", "POS", "REF", "ALT"]


class VcfParseError(Exception):
    """Raised when an uploaded file is not a valid VCF."""


def _decode_stream(raw_bytes, filename):
    """Return a text stream, transparently decompressing gzip files.

    Detection is based on the gzip magic number (0x1f 0x8b) so that a file
    named ".vcf" that is actually gzipped (or vice versa) is still handled.
    """
    is_gzip = raw_bytes[:2] == b"\x1f\x8b" or filename.lower().endswith(".gz")
    try:
        if is_gzip:
            data = gzip.decompress(raw_bytes)
        else:
            data = raw_bytes
        text = data.decode("utf-8", errors="replace")
    except (OSError, EOFError) as exc:
        raise VcfParseError(
            "The file could not be read. It may be corrupted or not a valid "
            "gzip archive."
        ) from exc
    return io.StringIO(text)


def parse_vcf(raw_bytes, filename):
    """Parse VCF bytes into a list of variant dicts.

    Returns a list of {chrom, pos, ref, alt} dictionaries.
    Raises VcfParseError for malformed or non-VCF input.
    """
    if not raw_bytes:
        raise VcfParseError("The uploaded file is empty.")

    stream = _decode_stream(raw_bytes, filename)

    variants = []
    header_seen = False
    col_index = {}
    checked_format = False

    for line_no, line in enumerate(stream, start=1):
        line = line.rstrip("\n").rstrip("\r")

        if not line:
            continue

        # Meta-information lines.
        if line.startswith("##"):
            if line_no == 1 and not line.startswith("##fileformat"):
                # First non-empty meta line should declare fileformat; if the
                # very first line is neither ## nor a valid start, flag later.
                pass
            checked_format = True
            continue

        # Column header line: #CHROM POS ID REF ALT ...
        if line.startswith("#CHROM"):
            headers = line.split("\t")
            col_index = {name: i for i, name in enumerate(headers)}
            missing = [c for c in REQUIRED_COLUMNS if c not in col_index]
            if missing:
                raise VcfParseError(
                    "VCF header is missing required column(s): "
                    + ", ".join(missing)
                )
            header_seen = True
            continue

        # Any other line starting with # that we don't recognise.
        if line.startswith("#"):
            continue

        # Data line - requires a header to have been seen.
        if not header_seen:
            raise VcfParseError(
                "No valid VCF header line (#CHROM ...) was found before the "
                "variant records. This does not look like a VCF file."
            )

        fields = line.split("\t")
        if len(fields) <= col_index["ALT"]:
            # Malformed record - skip but keep parsing.
            continue

        variants.append(
            {
                "chrom": fields[col_index["#CHROM"]],
                "pos": fields[col_index["POS"]],
                "ref": fields[col_index["REF"]],
                "alt": fields[col_index["ALT"]],
            }
        )

    if not header_seen:
        raise VcfParseError(
            "This file does not contain a VCF header line (#CHROM ...). "
            "Please upload a valid VCF file."
        )

    return variants


def _allowed_file(filename):
    lower = filename.lower()
    return lower.endswith(ALLOWED_EXTENSIONS)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "vcf_file" not in request.files:
        return render_template("index.html", error="No file part in the request.")

    file = request.files["vcf_file"]

    if file.filename == "":
        return render_template("index.html", error="No file selected. Please choose a VCF file.")

    if not _allowed_file(file.filename):
        return render_template(
            "index.html",
            error="Invalid file type. Please upload a .vcf or .vcf.gz file.",
        )

    raw_bytes = file.read()

    try:
        variants = parse_vcf(raw_bytes, file.filename)
    except VcfParseError as exc:
        return render_template("index.html", error=str(exc))
    except Exception:
        return render_template(
            "index.html",
            error="An unexpected error occurred while parsing the file.",
        )

    if not variants:
        return render_template(
            "index.html",
            filename=file.filename,
            variants=[],
            total=0,
            warning="The file was parsed successfully but contained no variant records.",
        )

    # Cap the number of rows rendered to keep the page responsive.
    display_limit = 5000
    total = len(variants)
    display_variants = variants[:display_limit]

    return render_template(
        "index.html",
        filename=file.filename,
        variants=display_variants,
        total=total,
        shown=len(display_variants),
        truncated=total > display_limit,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
