#!/usr/bin/env python3
"""Summarize text and JSONL application logs without modifying the input."""
from __future__ import annotations
import argparse, json, re, sys
from collections import Counter
from pathlib import Path
from typing import Sequence

LEVELS={"TRACE","DEBUG","INFO","WARN","WARNING","ERROR","CRITICAL","FATAL"}
ERROR_LEVELS={"ERROR","CRITICAL","FATAL"}
TEXT_PATTERN=re.compile(
    r"^\s*(?:\[(?P<bracket_time>[^\]]+)\]\s*)?"
    r"(?:(?P<iso_time>\d{4}-\d{2}-\d{2}[T ][^\s]+)\s+)?"
    r"(?P<level>TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|CRITICAL|FATAL)\b"
    r"\s*(?::|\||-)?\s*(?P<message>.*)$",re.IGNORECASE)

def parse_line(line: str) -> tuple[str,str] | None:
    """Return (severity, message) for supported JSONL or common text formats."""
    stripped=line.strip()
    if not stripped: return None
    if stripped.startswith("{"):
        try: payload=json.loads(stripped)
        except json.JSONDecodeError: return None
        if not isinstance(payload,dict): return None
        raw_level=payload.get("level",payload.get("severity",payload.get("log_level","")))
        raw_message=payload.get("message",payload.get("msg",payload.get("event","")))
        level=str(raw_level).strip().upper()
        if level=="WARN": level="WARNING"
        if level not in LEVELS: return None
        message=" ".join(str(raw_message).split()) or "(empty message)"
        return level,message
    match=TEXT_PATTERN.match(stripped)
    if not match: return None
    level=match.group("level").upper()
    if level=="WARN": level="WARNING"
    message=" ".join(match.group("message").split()) or "(empty message)"
    return level,message

def analyze_lines(lines: Sequence[str], top: int=5) -> dict:
    if top<1 or top>100: raise ValueError("--top must be between 1 and 100.")
    levels: Counter[str]=Counter(); errors: Counter[str]=Counter()
    parsed=0; unparsed=0; blank=0
    for line in lines:
        if not line.strip(): blank+=1; continue
        item=parse_line(line)
        if item is None: unparsed+=1; continue
        level,message=item; parsed+=1; levels[level]+=1
        if level in ERROR_LEVELS: errors[message]+=1
    return {"total_lines":len(lines),"parsed_lines":parsed,"unparsed_lines":unparsed,"blank_lines":blank,
            "severity_counts":dict(sorted(levels.items())),
            "top_errors":[{"message":message,"count":count} for message,count in errors.most_common(top)]}

def analyze_file(path: Path, top: int=5) -> dict:
    with path.open("r",encoding="utf-8-sig") as handle:
        return analyze_lines(handle.readlines(),top)

def build_parser() -> argparse.ArgumentParser:
    parser=argparse.ArgumentParser(description="Summarize common text logs and JSON Lines logs.")
    parser.add_argument("file",type=Path,help="Log file to inspect")
    parser.add_argument("--top",type=int,default=5,help="Number of frequent error messages to show (1–100; default: 5)")
    parser.add_argument("--json",action="store_true",help="Print machine-readable JSON")
    return parser

def main(argv: Sequence[str] | None=None) -> int:
    args=build_parser().parse_args(argv)
    try: result=analyze_file(args.file,args.top)
    except (OSError,UnicodeError,ValueError) as exc:
        print(f"LogLens: {exc}",file=sys.stderr); return 2
    if args.json: print(json.dumps(result,indent=2))
    else:
        print(f"LogLens report: {args.file}")
        print(f"Lines: {result['total_lines']}  |  Parsed: {result['parsed_lines']}  |  Unparsed: {result['unparsed_lines']}  |  Blank: {result['blank_lines']}")
        print("\nSeverity counts:")
        for level,count in result["severity_counts"].items(): print(f"  {level:8} {count}")
        print("\nFrequent errors:")
        if not result["top_errors"]: print("  No error-level messages found.")
        for item in result["top_errors"]: print(f"  {item['count']:>4}  {item['message']}")
    return 0

if __name__=="__main__": raise SystemExit(main())
