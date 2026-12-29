"""Check the release or replay selected Paper 3 studies in an isolated directory.

Run python replicate.py --help for the available modes. No mode downloads data.
"""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
OPER = Path("operating_studies")
MASTER = Path("reproducibility")
HOURLY = [
    ("hourly_trace/source_manifest.json", "hourly_trace/source_partitions"),
    ("extended_studies/additional_trace_manifest.json", "extended_studies/additional_trace_partitions"),
]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(base):
    entries = []
    for row in (base / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        expected, name = row.split("  ", 1)
        path = base / name
        if base not in path.resolve().parents or not path.is_file() or path.is_symlink():
            raise SystemExit(f"Missing or invalid file: {name}. Use a fresh extraction.")
        if digest(path) != expected:
            raise SystemExit(f"Checksum mismatch: {name}. Check for edits, line endings or overwritten results.")
        entries.append(Path(name))
    if len(set(entries)) != len(entries) or not entries:
        raise SystemExit(f"Duplicate or empty manifest in {base}")
    return entries


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_release():
    files = inventory(ROOT)
    nested = inventory(ROOT / OPER)
    if {OPER / f for f in nested} != {p for p in files if p.parts[0] == str(OPER)
                                    and p != OPER / "SHA256SUMS.txt"}:
        raise SystemExit("The two public inventories disagree.")
    for f in ("hourly_trace/source_manifest.json", "extended_studies/additional_trace_manifest.json",
              "hourly_trace/source_partitions/archive_members.json"):
        if read(ROOT / MASTER / f) != read(ROOT / OPER / f):
            raise SystemExit(f"Hourly source records disagree: {f}")
    source = ROOT / MASTER / "figure_sources"
    figures = read(source / "manifest.json")
    if sorted(x["number"] for x in figures) != list(range(1, 32)):
        raise SystemExit("Incomplete numbered figure set.")
    for x in figures:
        if digest(source / x["source_pdf"]) != x["source_sha256"]:
            raise SystemExit(f"Master figure source mismatch: {x['number']}")
    snap = ROOT / MASTER / "publication_snapshot"
    ref = read(snap / "record_manifest.json")
    for f, k in [("scaling.json", "data_sha256"), ("figure17_scaling.png", "figure_sha256")]:
        if digest(snap / f) != ref[k]:
            raise SystemExit(f"Scaling record mismatch: {f}")
    print(f"Verified {len(files)} files, both source indexes, 31 master figures and the timing snapshot.", flush=True)
    return files


def copy_file(old, new):
    new.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(old, new)


def stage_inputs(base, work, target):
    for record, folder in HOURLY:
        for item in read(ROOT / OPER / record)["partitions"]:
            name = Path(folder) / "day{day}_hour{hour:02d}.parquet".format(**item)
            candidates = (base / name, base / OPER / name, base / MASTER / name)
            src = next((p for p in candidates if p.is_file()), None)
            if src is None:
                raise SystemExit(f"Missing {name}. See 'Alibaba data and retrieval' in README.md.")
            if digest(src) != item["sha256"]:
                raise SystemExit(f"Hourly source mismatch: {src}. Check PyArrow and the upstream release.")
            copy_file(src, work / target / name)
    if target == MASTER:
        sample = Path("structural_studies/trace_sample.parquet")
        path = next((p for p in (base / sample, base / MASTER / sample, ROOT / MASTER / sample)
                     if p.is_file()), None)
        if not path:
            raise SystemExit("Missing execution-summary sample. See README.md for trace_read.py.")
        if digest(path) != read(ROOT / MASTER / "structural_studies/trace_metadata.json")["sha256_sample"]:
            raise SystemExit("Execution-summary checksum mismatch.")
        copy_file(path, work / MASTER / sample)


def equal_cell(a, b):
    if a == b:
        return True
    try:
        return math.isclose(float(a), float(b), abs_tol=1e-8, rel_tol=1e-8)
    except ValueError:
        return False


def check_outputs(rebuilt):
    from pymupdf import open as open_pdf
    archived = ROOT / OPER / "results"
    exact = 0
    for name in sorted(p.name for p in archived.iterdir() if p.suffix in {".pdf", ".csv"}):
        old, new = archived / name, rebuilt / name
        if not new.is_file() or new.stat().st_size == 0:
            raise SystemExit(f"Missing result: {name}")
        if old.suffix == ".pdf":
            with open_pdf(new) as pdf:
                if len(pdf) != 1 or not pdf[0].get_text().strip():
                    raise SystemExit(f"Unexpected figure format: {name}")
        if digest(old) == digest(new):
            exact += 1
            continue
        if old.suffix == ".pdf":
            print(f"{name} has different PDF bytes. Compare the plots before using this rendering.")
            continue
        with old.open(newline="", encoding="utf-8") as f, new.open(newline="", encoding="utf-8") as g:
            aa, bb = list(csv.reader(f)), list(csv.reader(g))
        if len(aa) != len(bb):
            raise SystemExit(f"Row count differs in {name}")
        for row, (a, b) in enumerate(zip(aa, bb), 1):
            if len(a) != len(b) or not all(equal_cell(x, y) for x, y in zip(a, b)):
                raise SystemExit(f"Disagreement in {name}, row {row}")
        print(f"{name} matches to numerical tolerance, with different file bytes.")
    print(f"Journal outputs with identical bytes: {exact}/8.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="Check the archive only. Standard library only.")
    group.add_argument("--article", action="store_true", help="Check the saved article results and redraw four figures.")
    group.add_argument("--rebuild", action="store_true", help="Recompute article results using 72 local extracts.")
    group.add_argument("--full", action="store_true", help="As --rebuild, also solve the large EC.7 certificate.")
    group.add_argument("--master-trace", action="store_true", help="Test master trace inputs and policies and redraw 31 figures.")
    parser.add_argument("--inputs", type=Path, help="A directory holding the input tree. Defaults to this checkout.")
    parser.add_argument("--output", type=Path, help="Retain selected outputs in a new, empty destination path.")
    args = parser.parse_args()
    if args.check and (args.output or args.inputs):
        parser.error("--check needs no inputs or output path.")
    if args.inputs and not (args.rebuild or args.full or args.master_trace):
        parser.error("Choose --rebuild, --full or --master-trace when supplying inputs.")
    if args.output and args.output.exists():
        parser.error("Choose a new path for --output. Existing files will not be overwritten.")
    if sys.version_info < (3, 11):
        parser.error("Use Python 3.12 as specified in README.md.")
    files = verify_release()
    if args.check:
        return
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", MPLBACKEND="Agg",
               OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    env.pop("PYTHONOPTIMIZE", None)
    with tempfile.TemporaryDirectory(prefix="flexibility-") as tmp:
        work = Path(tmp)
        for f in files:
            copy_file(ROOT / f, work / f)

        def run(*args):
            print("Running", " ".join(str(x) for x in args), flush=True)
            subprocess.run([sys.executable, "-B", *args], cwd=work, env=env, check=True)

        if args.full or args.rebuild or args.master_trace:
            stage_inputs((args.inputs or ROOT).resolve(), work, MASTER if args.master_trace else OPER)
        if args.master_trace:
            run(MASTER / "run_replay.py", "--trace-data")
            run(MASTER / "structural_studies/trace_study.py")
            run(MASTER / "render_figure_sources.py", "--output-dir", "redrawn_figures")
            outputs = work / "redrawn_figures"
            if len(list(outputs.glob("*.pdf"))) != 31:
                raise SystemExit("Expected 31 redrawn vector figures.")
            print("Rebuilt the master figures. Check the archived timing record for Figure 17.")
        else:
            outputs = work / OPER / "results"
            for p in outputs.glob("*.pdf"):
                p.unlink()
            if args.rebuild or args.full:
                for p in outputs.glob("*.csv"):
                    p.unlink()
                run(OPER / "run.py", *(["--full"] if args.full else []))
            else:
                run(OPER / "plots.py")
            run("verification/revision_checks.py")
            check_outputs(outputs)
            if not (args.article or args.full or args.rebuild):
                run(MASTER / "run_replay.py")
        if args.output:
            shutil.copytree(outputs, args.output)
            if args.full:
                cert = "window_certificate_results.json"
                copy_file(work / OPER / "extended_studies" / cert, args.output / cert)
            print(f"Saved results in {args.output}")
    print("Requested checks completed in a temporary copy. Archived files are unchanged.")


if __name__ == "__main__":
    main()

