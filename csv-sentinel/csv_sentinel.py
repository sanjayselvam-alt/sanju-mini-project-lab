#!/usr/bin/env python3
"""Read-only CSV quality auditor with deterministic JSON reporting."""
from __future__ import annotations
import argparse, csv, json, sys
from collections import Counter
from pathlib import Path
from typing import IO, Sequence

def analyze_stream(stream: IO[str], required_columns: Sequence[str]=()) -> dict:
    reader=csv.reader(stream,strict=True)
    try:
        headers=next(reader,None)
    except csv.Error as exc:
        return {"file":None,"headers":[],"record_count":0,"blank_rows":[],"duplicate_rows":[],
                "malformed_rows":[{"line":max(reader.line_num,1),"error":str(exc)}],
                "missing_required_columns":list(required_columns),"duplicate_headers":[],"issues":1,"ok":False}
    if headers is None: headers=[]
    headers=[header.strip() for header in headers]
    counts=Counter(headers)
    duplicate_headers=sorted(name for name,count in counts.items() if name and count>1)
    missing_required=[column for column in required_columns if column not in headers]
    record_count=0; blank_rows=[]; duplicate_rows=[]; malformed_rows=[]; seen={}
    expected=len(headers)
    while True:
        try: row=next(reader)
        except StopIteration: break
        except csv.Error as exc:
            malformed_rows.append({"line":max(reader.line_num,1),"error":str(exc)})
            break
        line_number=reader.line_num
        if not row or (len(row)==1 and not row[0].strip()): continue
        record_count+=1
        if len(row)!=expected:
            malformed_rows.append({"line":line_number,"expected_columns":expected,"actual_columns":len(row)})
            continue
        empty_columns=[headers[i] or f"column_{i+1}" for i,value in enumerate(row) if not value.strip()]
        if empty_columns: blank_rows.append({"line":line_number,"columns":empty_columns})
        normalized=tuple(value.strip().casefold() for value in row)
        if normalized in seen: duplicate_rows.append({"line":line_number,"first_seen_line":seen[normalized]})
        else: seen[normalized]=line_number
    issues=len(blank_rows)+len(duplicate_rows)+len(malformed_rows)+len(missing_required)+len(duplicate_headers)
    return {"file":None,"headers":headers,"record_count":record_count,"blank_rows":blank_rows,
            "duplicate_rows":duplicate_rows,"malformed_rows":malformed_rows,
            "missing_required_columns":missing_required,"duplicate_headers":duplicate_headers,
            "issues":issues,"ok":issues==0}

def analyze_file(path: Path, required_columns: Sequence[str]=()) -> dict:
    with path.open("r",encoding="utf-8-sig",newline="") as handle:
        result=analyze_stream(handle,required_columns)
    result["file"]=str(path)
    return result

def build_parser() -> argparse.ArgumentParser:
    parser=argparse.ArgumentParser(description="Audit CSV structure and common data-quality issues without modifying the input.")
    parser.add_argument("file",type=Path,help="CSV file to inspect")
    parser.add_argument("--required-column",action="append",default=[],dest="required_columns",help="Column that must exist; may be repeated")
    parser.add_argument("--json",action="store_true",help="Print machine-readable JSON")
    return parser

def main(argv: Sequence[str] | None=None) -> int:
    args=build_parser().parse_args(argv)
    try: result=analyze_file(args.file,args.required_columns)
    except (OSError,UnicodeError,csv.Error) as exc:
        print(f"CSV Sentinel: {exc}",file=sys.stderr); return 2
    if args.json: print(json.dumps(result,indent=2))
    else:
        print(f"{'PASS' if result['ok'] else 'REVIEW'}: {result['file']}")
        print(f"Rows: {result['record_count']}  |  Issues: {result['issues']}")
        for key,label in (("missing_required_columns","Missing required columns"),("duplicate_headers","Duplicate headers"),
                          ("blank_rows","Rows with blank cells"),("duplicate_rows","Duplicate rows"),("malformed_rows","Malformed rows")):
            if result[key]: print(f"{label}: {result[key]}")
    return 0 if result["ok"] else 1

if __name__=="__main__": raise SystemExit(main())
