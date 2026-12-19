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

OLD_ZOOM_IN = "document.getElementById('zoom-in')?.addEventListener('click',()=>{camera.position.multiplyScalar(.86);controls.update()});"
OLD_ZOOM_OUT = "document.getElementById('zoom-out')?.addEventListener('click',()=>{camera.position.multiplyScalar(1.16);controls.update()});"
CORRUPT_MODULE_TAIL = "ut(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),1900)}"
QUIZ_REPAIR = r"""const quiz=[
 {q:'Which statement best describes ancient Mars?',opts:['There is no evidence of ancient water','Geology records rivers, lakes and water alteration','Oceans cover the surface today'],correct:1,why:'Channels, deltas, lake sediments and altered minerals provide strong evidence for ancient water.'},
 {q:'What is the status of ancient Martian microbial life?',opts:['Confirmed','Unconfirmed','Ruled out'],correct:1,why:'Potential biosignatures are under investigation, but no organism or definitive fossil has been confirmed.'},
 {q:'What is the best-supported form of present-day water at many Martian locations?',opts:['Buried or polar ice','Open seas','Large surface rivers'],correct:0,why:'Water ice is confirmed regionally through surface and orbital observations.'},
 {q:'Why should the blue candidate markers be treated cautiously?',opts:['They are confirmed NASA ice sites','Their depth units and source are unspecified','They are all rover landing sites'],correct:1,why:'The supplied coordinates and depths have not been verified against geospatial mission datasets.'},
 {q:'Has present-day microbial life been detected on Mars?',opts:['Yes, definitively','No direct evidence has been confirmed','Only in the polar caps'],correct:1,why:'No living Martian organism or confirmed present-day biological activity has been detected.'},
 {q:'What is the main material in the north polar layered deposits?',opts:['Mostly water ice and dust','Pure carbon dioxide ice only','Liquid water'],correct:0,why:'The north polar layered deposits are dominated by water ice with dust-rich layers; seasonal CO₂ frost also forms.'},
 {q:'What has repeat HiRISE imaging shown at Nili Patera?',opts:['Dunes are fixed forever','Dunes and ripples migrate and change','A permanent liquid lake'],correct:1,why:'Repeat images show migrating dunes, changing ripples and avalanches on lee slopes.'}
];
let qIndex=0,score=0,answered=false;
const overlay=document.getElementById('quiz-overlay'),quizBody=document.getElementById('quiz-body');
function renderQuizResult(){
 quizBody.innerHTML='<h3>Knowledge check complete</h3><p>You scored '+score+' / '+quiz.length+'</p><p>'+(score===quiz.length?'Excellent scientific reasoning.':score>=3?'Good progress. Review the evidence labels and try again.':'Review the module and try another round.')+'</p><button id="quiz-retry" type="button">Retake quiz</button>';
 document.getElementById('quiz-retry').addEventListener('click',startQuiz);
}
function renderQuestion(){
 answered=false;
 const q=quiz[qIndex];
 quizBody.innerHTML='<p>Question '+(qIndex+1)+' of '+quiz.length+' · Score '+score+'</p><h3>'+q.q+'</h3><div class="quiz-options">'+q.opts.map((o,i)=>'<button type="button" data-answer="'+i+'">'+String.fromCharCode(65+i)+'. '+o+'</button>').join('')+'</div><p id="quiz-feedback" aria-live="polite"></p><button id="quiz-next" type="button" disabled>'+(qIndex===quiz.length-1?'See result':'Next question')+' →</button>';
 const options=Array.from(quizBody.querySelectorAll('[data-answer]'));
 options.forEach((option,index)=>option.addEventListener('click',()=>{
  if(answered)return;
  answered=true;
  const correct=index===q.correct;
  if(correct)score++;
  options.forEach((item,i)=>{
   item.disabled=true;
   if(i===q.correct)item.style.borderColor='#65b88b';
   else if(i===index)item.style.borderColor='#d77a75';
  });
  document.getElementById('quiz-feedback').textContent=(correct?'Correct. ':'Not quite. ')+q.why;
  document.getElementById('quiz-next').disabled=false;
 }));
 document.getElementById('quiz-next').addEventListener('click',()=>{
  if(!answered)return;
  if(qIndex<quiz.length-1){qIndex++;renderQuestion();}
  else renderQuizResult();
 });
}
function startQuiz(){qIndex=0;score=0;renderQuestion();}
document.getElementById('quiz-open').addEventListener('click',()=>{startQuiz();overlay.classList.add('open')});
document.getElementById('quiz-close').addEventListener('click',()=>overlay.classList.remove('open'));
overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.classList.remove('open')});
document.addEventListener('keydown',e=>{if(e.key==='Escape')overlay.classList.remove('open')});
"""

NEW_HELPER_AND_HANDLERS = """function zoomRelativeToTarget(factor){
 const offset=camera.position.clone().sub(controls.target);
 const currentDistance=offset.length();
 if(!Number.isFinite(currentDistance)||currentDistance===0)return;
 const nextDistance=THREE.MathUtils.clamp(currentDistance*factor,controls.minDistance,controls.maxDistance);
 offset.setLength(nextDistance);
 camera.position.copy(controls.target).add(offset);
 controls.update();
}
document.getElementById('zoom-in')?.addEventListener('click',()=>zoomRelativeToTarget(0.82));
document.getElementById('zoom-out')?.addEventListener('click',()=>zoomRelativeToTarget(1.22));"""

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

    # Replace the previously truncated knowledge-check handler as one bounded
    # section. Its broken template/condition prevented the ES module from parsing.
    quiz_start = module_source.find("const quiz=[")
    quiz_end = module_source.find("let toastTimer;function toast(msg){", quiz_start)
    if quiz_start < 0 or quiz_end < 0:
        raise SystemExit("Could not safely locate the damaged quiz block")
    module_source = module_source[:quiz_start] + QUIZ_REPAIR + "\n" + module_source[quiz_end:]

    # The source had an unmatched fragment after the first valid app startup.
    # This made the ES module fail to parse, so Three.js never created the globe.
    # Keep the newer high-quality resize/animation loop and discard the duplicate tail.
    if CORRUPT_MODULE_TAIL in module_source:
        tail_index = module_source.rfind(CORRUPT_MODULE_TAIL)
        valid_prefix = module_source[:tail_index]
        duplicate_footer = module_source[tail_index:]
        if (
            tail_index < int(len(module_source) * 0.75)
            or "function resize()" not in duplicate_footer
            or "requestAnimationFrame(animate)" not in duplicate_footer
        ):
            raise SystemExit("Malformed fragment is not at the end of the duplicated module footer; refusing to truncate")
        # Recover the real resize and animation loop from the duplicate footer.
        # The prior cleanup removed this block along with the corrupt fragment,
        # leaving a valid WebGL renderer with no requestAnimationFrame loop.
        resize_start = duplicate_footer.find("function resize()")
        animate_start = duplicate_footer.find("function animate()", resize_start)
        animate_call_end = duplicate_footer.find("animate();", animate_start)
        if resize_start < 0 or animate_start < 0 or animate_call_end < 0:
            raise SystemExit("Could not recover the resize/animation loop from the duplicate footer")
        recovered_footer = duplicate_footer[resize_start:animate_call_end + len("animate();")]
        print("DEBUG module start:", repr(module_source[:1400]))
        print("DEBUG prefix tail:", repr(valid_prefix[-2600:]))
        print("DEBUG current suffix after animation:", repr(duplicate_footer[animate_call_end + len("animate();"):]))
        print("DEBUG duplicate footer start:", repr(duplicate_footer[:1400]))
        print("DEBUG duplicate footer end:", repr(duplicate_footer[-900:]))
        print("DEBUG recovered footer:", repr(recovered_footer))
        if "renderer.render(scene,camera)" not in recovered_footer:
            raise SystemExit("Recovered animation loop does not call the Mars renderer")
        module_source = valid_prefix.rstrip() + "\n" + recovered_footer.rstrip() + "\n}\n"
        print("Restored the resize handler and requestAnimationFrame render loop.")
        print(f"Removed malformed duplicate module footer ({len(duplicate_footer)} characters).")
    elif "ut(toastTimer)" in module_source:
        raise SystemExit("Unexpected malformed toast fragment in Mars module; refusing to alter the app")

    # The 3D scene is primary; optional panels may not be present on every
    # viewport/layout. Do not let an absent optional DOM control abort startup.
    module_source, optional_bindings = re.subn(
        r"(document\.getElementById\(['\"][^'\"]+['\"]\))\.addEventListener",
        r"\1?.addEventListener",
        module_source,
    )
    print(f"Made {optional_bindings} optional DOM event bindings null-safe.")

    module_source, optional_object_bindings = re.subn(
        r"(?<![\w.])([A-Za-z_$][\w$]*)\.addEventListener\(",
        r"\1?.addEventListener(",
        module_source,
    )
    print(f"Made {optional_object_bindings} object event bindings null-safe.")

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
    if "setTab('overview')" not in module_source:
        raise SystemExit("Mars startup call is missing after repairing the module footer")
    module_source = module_source.replace(NEW_HELPER_AND_HANDLERS + "\n\n", NEW_HELPER_AND_HANDLERS + "\n")
    renderer_match = re.search(r"const renderer\s*=\s*new THREE\.WebGLRenderer\(\{canvas,[^;]+\}\);", module_source)
    if not renderer_match:
        raise SystemExit("Could not find Three.js WebGL renderer constructor")
    module_source = (
        module_source[:renderer_match.end()]
        + "\ncanvas.dataset.rendererStatus='created';"
        + module_source[renderer_match.end():]
    )
    mars_mesh_match = re.search(r"const mars\s*=\s*new THREE\.Mesh\([^;]+\);", module_source)
    if not mars_mesh_match:
        raise SystemExit("Could not find Mars globe mesh construction")
    module_source = (
        module_source[:mars_mesh_match.end()]
        + "\ncanvas.dataset.marsMesh='created';"
        + module_source[mars_mesh_match.end():]
    )
    renderer_wrapper = (
        "\nconst originalMarsRender=renderer.render.bind(renderer);"
        + "\nrenderer.render=function(scene,camera){const result=originalMarsRender(scene,camera);canvas.dataset.rendered='true';canvas.dataset.drawCalls=String(renderer.info.render.calls);canvas.dataset.triangles=String(renderer.info.render.triangles);canvas.dataset.frameCount=String((Number(canvas.dataset.frameCount)||0)+1);return result};"
    )
    renderer_marker = "canvas.dataset.rendererStatus='created';"
    if renderer_marker not in module_source:
        raise SystemExit("WebGL renderer instrumentation marker is missing")
    module_source = module_source.replace(renderer_marker, renderer_marker + renderer_wrapper, 1)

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

    # The loader is fetched asynchronously and replaces the page using document.write.
    # Some browsers do not run module scripts in that rewritten document. Reinsert the
    # exact hash-authorized module after the import map has been parsed.
    module_bootstrap_repair = r"""
        const marsModuleMatch=html.match(/<script type="module">([\s\S]*?)<\/script>/);
        if(marsModuleMatch && !document.body.classList.contains('webgl-ready')){
          const oldModule=document.querySelector('script[type="module"]');
          if(oldModule)oldModule.remove();
          const runnableModule=document.createElement('script');
          runnableModule.type='module';
          runnableModule.textContent=marsModuleMatch[1];
          document.body.appendChild(runnableModule);
        }
"""
    close_marker = "        document.close();"
    if close_marker not in updated_bootstrap:
        raise SystemExit("Could not locate loader document rewrite completion")
    if "marsModuleMatch" not in updated_bootstrap:
        updated_bootstrap = updated_bootstrap.replace(
            close_marker,
            close_marker + "\n" + module_bootstrap_repair,
            1,
        )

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
