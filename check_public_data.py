"""Conservative tracked-filename guard; not copyright or secret detection."""
from pathlib import PurePosixPath
import subprocess
import sys

ALLOWED_CSV = {
    "data/demo.csv","data/industry_groups.csv","data/classification_rules.csv",
    "examples/fictional_evidence.csv","examples/fictional_reviews.csv",
    "examples/evidence_template.csv","examples/review_template.csv",
}
PRIVATE_ROOTS={"private_data","output","research"}
REVIEW_EXTS={".csv",".tsv",".xlsx",".xls",".xlsm",".parquet",".sqlite",".db",".pkl",".zip",".json",".pdf",".html",".jsonl",".ndjson",".pem",".key"}


def flagged(paths):
    bad=[]
    for value in paths:
        p=PurePosixPath(value)
        if any(part in PRIVATE_ROOTS for part in p.parts) or (p.suffix.lower() in REVIEW_EXTS and value not in ALLOWED_CSV):
            bad.append(value)
        elif p.name==".env" or p.name.startswith(".env."):
            bad.append(value)
    return bad


def main():
    raw=subprocess.check_output(["git","ls-files","-z"])
    paths=[p.decode("utf-8",errors="surrogateescape") for p in raw.split(b"\0") if p]
    bad=flagged(paths)
    if bad:
        print("Potential private or data files tracked; review authorization and remove them from any public commit:")
        for path in bad:print(path)
        return 1
    print("Tracked-name check passed. This does not verify license, file content, or data rights.")
    return 0

if __name__=="__main__":
    sys.exit(main())
