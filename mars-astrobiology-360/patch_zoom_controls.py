#!/usr/bin/env python3
"""Patch Mars zoom handlers during the GitHub Pages build and refresh CSP hashes.

The application is stored as a gzip-compressed, base64-encoded HTML document.
Keeping the small deterministic transform here avoids hand-editing a binary
payload and ensures the deployed HTML and its hash-based CSP stay in sync.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSET = ROOT / "mars-app.gz.b64"
LOADER = ROOT / "index.html"

OLD_ZOOM_IN = "document.getElementById('zoom-in').addEventListener('click',()=>{camera.position.multiplyScalar(.86);controls.update()});"
OLD_ZOOM_OUT = "document.getElementById('zoom-out').addEventListener('click',()=>{camera.position.multiplyScalar(1.16);controls.update()});"
CORRUPT_MODULE_TAIL = "ut(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),1900)}"

NEW_HELPER_AND_HANDLERS = """function zoomRelativeToTarget(factor){
 const offset=camera.position.clone().sub(controls.target);
 const currentDistance=offset.length();
 if(!Number.isFinite(currentDistance)||currentDistance===0)return;
 const nextDistance=THREE.MathUtils.clamp(currentDistance*factor,controls.minDistance,controls.maxDistance);
 offset.setLength(nextDistance);
 camera.position.copy(controls.target).add(offset);
 controls.update();
}
document.getElementById('zoom-in').addEventListener('click',()=>zoomRelativeToTarget(0.82));
document.getElementById('zoom-out').addEventListener('click',()=>zoomRelativeToTarget(1.22));"""

def csp_hash(source: str) -> str:
    digest = hashlib.sha256(source.encode("utf-8")).digest()
    return "'sha256-" + base64.b64encode(digest).decode("ascii") + "'"

def require_script(document: str, script_type: str) -> re.Match[str]:
    match = re.search(
        r'<script type="' + re.escape(script_type) + r'">(.*?)</script>',
        document,
        re.DOTALL,
    )
    if not match:
        raise SystemExit(f"Missing application {script_type} script")
    return match

def main() -> None:
    encoded_asset = base64.b64decode(ASSET.read_text(encoding="ascii").strip(), validate=True)
    app_html = gzip.decompress(encoded_asset).decode("utf-8")
    module_match = require_script(app_html, "module")
    module_source = module_match.group(1)
    old_module_hash = csp_hash(module_source)

    # The source had an unmatched fragment after the first valid app startup.
    # This made the ES module fail to parse, so Three.js never created the globe.
    # Keep the newer high-quality resize/animation loop and discard the duplicate tail.
    if CORRUPT_MODULE_TAIL in module_source:
        tail_index = module_source.index(CORRUPT_MODULE_TAIL)
        valid_prefix = module_source[:tail_index]
        last_startup = valid_prefix.rfind("setTab('overview');")
        duplicate_footer = module_source[tail_index:]
        if (
            tail_index < int(len(module_source) * 0.75)
            or last_startup < len(module_source) - 2048
            or "function resize()" not in duplicate_footer
            or "requestAnimationFrame(animate)" not in duplicate_footer
            or "setTab('overview');" not in duplicate_footer
        ):
            raise SystemExit("Malformed fragment is not the duplicated module footer; refusing to truncate")
        module_source = valid_prefix.rstrip() + "\n"
    elif "ut(toastTimer)" in module_source:
        raise SystemExit("Unexpected malformed toast fragment in Mars module; refusing to alter the app")

    if OLD_ZOOM_IN in module_source and OLD_ZOOM_OUT in module_source:
        module_source = module_source.replace(
            OLD_ZOOM_IN + "\n" + OLD_ZOOM_OUT,
            NEW_HELPER_AND_HANDLERS,
            1,
        )
        # Handle files where the two listeners are not separated by one newline.
        if OLD_ZOOM_IN in module_source:
            module_source = module_source.replace(OLD_ZOOM_IN, NEW_HELPER_AND_HANDLERS, 1)
            if OLD_ZOOM_OUT in module_source:
                module_source = module_source.replace(OLD_ZOOM_OUT, "", 1)
    elif (
        "function zoomRelativeToTarget(factor)" in module_source
        and "zoomRelativeToTarget(0.82)" in module_source
        and "zoomRelativeToTarget(1.22)" in module_source
    ):
        pass
    else:
        raise SystemExit("Could not safely identify the original Mars zoom handlers; refusing to alter the app")

    # Remove any accidental blank line left where the paired old handlers were replaced.
    if "ut(toastTimer)" in module_source:
        raise SystemExit("Malformed trailing toast fragment remains in Mars module")
    if not module_source.rstrip().endswith("setTab('overview');"):
        raise SystemExit("Mars module did not end at its valid application startup")
    module_source = module_source.replace(NEW_HELPER_AND_HANDLERS + "\n\n", NEW_HELPER_AND_HANDLERS + "\n")
    app_html = app_html[:module_match.start(1)] + module_source + app_html[module_match.end(1):]
    new_module_hash = csp_hash(module_source)

    loader_html = LOADER.read_text(encoding="utf-8")
    bootstrap_match = re.search(r"<script>(.*?)</script>", loader_html, re.DOTALL)
    if not bootstrap_match:
        raise SystemExit("Missing loader bootstrap script")
    bootstrap_source = bootstrap_match.group(1)
    old_bootstrap_hash = csp_hash(bootstrap_source)
    if old_module_hash not in loader_html or old_bootstrap_hash not in loader_html:
        raise SystemExit("The loader CSP does not match the original application/bootstrap scripts")

    version = os.environ.get("GITHUB_SHA", "mars-zoom-target-fix")[:12]
    updated_bootstrap = re.sub(
        r"(\./mars-app\.gz\.b64\?v=)[^']+",
        lambda match: match.group(1) + version,
        bootstrap_source,
        count=1,
    )
    if updated_bootstrap == bootstrap_source and "mars-app.gz.b64?v=" not in bootstrap_source:
        raise SystemExit("Could not locate the module asset cache-version query")

    loader_html = loader_html.replace(old_module_hash, new_module_hash, 1)
    loader_html = loader_html.replace(
        bootstrap_source,
        updated_bootstrap,
        1,
    )
    loader_html = loader_html.replace(old_bootstrap_hash, csp_hash(updated_bootstrap), 1)

    # Deterministic gzip metadata makes repeat builds produce stable payloads.
    compressed = gzip.compress(app_html.encode("utf-8"), compresslevel=9, mtime=0)
    ASSET.write_text(base64.b64encode(compressed).decode("ascii") + "\n", encoding="ascii")
    LOADER.write_text(loader_html, encoding="utf-8")

    if "camera.position.multiplyScalar(.86)" in app_html or "camera.position.multiplyScalar(1.16)" in app_html:
        raise SystemExit("Old camera-centred zoom handlers remain after patching")
    if "zoomRelativeToTarget(0.82)" not in app_html or "zoomRelativeToTarget(1.22)" not in app_html:
        raise SystemExit("Target-relative zoom handlers were not written")
    print("Mars globe module syntax repaired, target-relative zoom controls applied, and CSP hashes refreshed.")

if __name__ == "__main__":
    main()
