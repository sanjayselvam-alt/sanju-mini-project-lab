const { chromium } = require("playwright");

const ITERATIONS = 10;
const BASE_URL = "http://127.0.0.1:8765/mars-astrobiology-360/";

(async () => {
  const browser = await chromium.launch({
    headless: true,
    args: [
      "--no-sandbox",
      "--disable-dev-shm-usage",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
      "--use-gl=angle",
      "--use-angle=swiftshader",
      "--enable-unsafe-swiftshader"
    ]
  });

  const results = [];
  try {
    // Shared context keeps downloaded Three.js modules cached while every pass
    // still gets a fresh page and a clean application boot.
    const context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
      deviceScaleFactor: 1
    });

    for (let iteration = 1; iteration <= ITERATIONS; iteration++) {
      const page = await context.newPage();
      const pageErrors = [];
      const criticalConsoleErrors = [];
      const failedRequests = [];
      const badResponses = [];

      page.on("pageerror", error => pageErrors.push({
        message: error.message,
        stack: error.stack
      }));
      page.on("console", message => {
        if (message.type() === "error") {
          const detail = message.text();
          if (/module script|module specifier|content security policy|refused to|three\.module|orbitcontrols|webgl|uncaught/i.test(detail)) {
            criticalConsoleErrors.push(detail);
          }
        }
      });
      page.on("requestfailed", request => failedRequests.push({
        url: request.url(),
        error: request.failure()?.errorText || "unknown"
      }));
      page.on("response", response => {
        if (response.status() >= 500) {
          badResponses.push({url: response.url(), status: response.status()});
        }
      });

      try {
        const response = await page.goto(BASE_URL, {
          waitUntil: "domcontentloaded",
          timeout: 45000
        });
        if (!response || !response.ok()) {
          throw new Error("page load failed with HTTP " + (response?.status() ?? "no response"));
        }

        let frameWaitError = "";
        try {
          await page.waitForFunction(() => {
            const canvas = document.querySelector("#mars-canvas");
            return canvas?.dataset.rendererStatus === "created" &&
              canvas?.dataset.marsMesh === "created" &&
              canvas?.dataset.rendered === "true" &&
              Number(canvas.dataset.frameCount) >= 3 &&
              Number(canvas.dataset.drawCalls) > 0 &&
              Number(canvas.dataset.triangles) > 0;
          }, null, { timeout: 30000 });
        } catch (error) {
          frameWaitError = error.message;
        }

        const state = await page.evaluate(() => {
          const canvas = document.querySelector("#mars-canvas");
          if (!canvas) return {canvas:false};
          const rect = canvas.getBoundingClientRect();
          const style = getComputedStyle(canvas);
          return {
            canvas: true,
            rendererStatus: canvas.dataset.rendererStatus,
            marsMesh: canvas.dataset.marsMesh,
            rendered: canvas.dataset.rendered,
            frameCount: Number(canvas.dataset.frameCount || 0),
            drawCalls: Number(canvas.dataset.drawCalls || 0),
            triangles: Number(canvas.dataset.triangles || 0),
            width: canvas.width,
            height: canvas.height,
            cssWidth: Math.round(rect.width),
            cssHeight: Math.round(rect.height),
            display: style.display,
            visibility: style.visibility,
            webgl2: !!canvas.getContext("webgl2"),
            readyClass: document.body.classList.contains("webgl-ready"),
            title: document.title
          };
        });

        if (!state.canvas || !state.webgl2 || !state.readyClass ||
            state.rendererStatus !== "created" || state.marsMesh !== "created" ||
            state.rendered !== "true" || state.frameCount < 3 ||
            state.drawCalls < 1 || state.triangles < 1 ||
            state.width < 100 || state.height < 100 ||
            state.cssWidth < 100 || state.cssHeight < 100 ||
            state.display === "none" || state.visibility === "hidden") {
          throw new Error("render-state assertion failed: " + JSON.stringify({
            state,
            frameWaitError,
            pageErrors,
            criticalConsoleErrors,
            failedRequests,
            bodyText: await page.locator("body").innerText().catch(() => "")
          }));
        }
        if (pageErrors.length || criticalConsoleErrors.length || failedRequests.length || badResponses.length) {
          throw new Error("browser errors: " + JSON.stringify({
            pageErrors, criticalConsoleErrors, failedRequests, badResponses
          }));
        }

        // Verify the two camera controls are present and work without runtime errors.
        const zoomIn = page.locator("#zoom-in");
        const zoomOut = page.locator("#zoom-out");
        if (await zoomIn.count() !== 1 || await zoomOut.count() !== 1) {
          throw new Error("zoom controls are missing");
        }
        await zoomIn.click();
        await zoomOut.click();
        if (pageErrors.length) {
          throw new Error("zoom interaction produced a runtime error: " + JSON.stringify(pageErrors));
        }

        if (iteration === 1) {
          await page.locator("#mars-canvas").screenshot({ path: "/tmp/mars-3d-smoke.png" });
        }

        results.push({
          iteration,
          passed: true,
          frames: state.frameCount,
          drawCalls: state.drawCalls,
          triangles: state.triangles,
          canvas: state.width + "x" + state.height
        });
        console.log("Mars WebGL check " + iteration + "/" + ITERATIONS + " passed: " + JSON.stringify(results[results.length - 1]));
      } catch (error) {
        throw new Error("Mars WebGL check " + iteration + "/" + ITERATIONS + " failed: " + error.message);
      } finally {
        await page.close();
      }
    }

    await context.close();
    if (results.length !== ITERATIONS || results.some(result => !result.passed)) {
      throw new Error("Not all 10 Mars WebGL checks passed: " + JSON.stringify(results));
    }
    console.log("PASS: " + results.length + "/" + ITERATIONS + " independent Mars WebGL page boots rendered a visible globe and passed zoom-control interaction.");
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
