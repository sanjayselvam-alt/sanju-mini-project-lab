#!/usr/bin/env python3
"""Small, read-only HTTP endpoint health checker."""
from __future__ import annotations
import argparse, json, time
from dataclasses import asdict, dataclass
from typing import Sequence
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

@dataclass(frozen=True)
class CheckResult:
    url: str
    ok: bool
    status_code: int | None
    elapsed_ms: float
    error: str | None = None

def check_url(url: str, timeout: float = 5.0) -> CheckResult:
    """Check an HTTP(S) URL with a small GET request; never retain its body."""
    started=time.perf_counter()
    try:
        parsed=urlsplit(url)
        if parsed.scheme.lower() not in {"http","https"} or not parsed.hostname:
            raise ValueError("URL must be an absolute http:// or https:// URL.")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("URLs containing embedded credentials are not allowed.")
        if not 0.1 <= timeout <= 60:
            raise ValueError("Timeout must be between 0.1 and 60 seconds.")
        request=Request(url,headers={"User-Agent":"API-Pulse/1.0","Accept":"*/*"},method="GET")
        try:
            with urlopen(request,timeout=timeout) as response:
                status=int(response.status)
                response.read(1)
        except HTTPError as exc:
            status=int(exc.code)
            exc.close()
        elapsed=(time.perf_counter()-started)*1000
        return CheckResult(url,200 <= status < 400,status,round(elapsed,2))
    except (ValueError,URLError,TimeoutError,OSError) as exc:
        elapsed=(time.perf_counter()-started)*1000
        reason=getattr(exc,"reason",None)
        message=str(reason if reason is not None else exc).strip() or exc.__class__.__name__
        return CheckResult(url,False,None,round(elapsed,2),message)

def build_parser() -> argparse.ArgumentParser:
    parser=argparse.ArgumentParser(description="Check HTTP/HTTPS endpoint availability and latency. Response bodies are not saved.")
    parser.add_argument("urls",nargs="+",help="One or more absolute HTTP(S) URLs")
    parser.add_argument("--timeout",type=float,default=5.0,help="Per-endpoint timeout in seconds (0.1–60; default: 5)")
    parser.add_argument("--json",action="store_true",help="Print machine-readable JSON")
    return parser

def main(argv: Sequence[str] | None=None) -> int:
    args=build_parser().parse_args(argv)
    results=[asdict(check_url(url,args.timeout)) for url in args.urls]
    if args.json:
        print(json.dumps(results,indent=2))
    else:
        for result in results:
            state="UP" if result["ok"] else "DOWN"
            status=str(result["status_code"]) if result["status_code"] is not None else "—"
            line=f"{state:4}  {status:>3}  {result['elapsed_ms']:>8.2f} ms  {result['url']}"
            if result["error"]: line+=f"  ({result['error']})"
            print(line)
        passed=sum(1 for item in results if item["ok"])
        print(f"\n{passed}/{len(results)} endpoint(s) healthy")
    return 0 if all(item["ok"] for item in results) else 1

if __name__=="__main__":
    raise SystemExit(main())
