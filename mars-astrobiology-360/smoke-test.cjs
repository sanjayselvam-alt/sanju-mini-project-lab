const { chromium } = require("playwright");

(async () => {
  const pageErrors = [];
  const consoleErrors = [];
  const failedRequests = [];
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

  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 1000 },
      deviceScaleFactor: 1
    });
    page.on("pageerror", error => pageErrors.push({message:error.message,stack:error.stack}));
    page.on("console", message => {
      if (message.type() === "error") consoleErrors.push(message.text());
    });
    page.on("requestfailed", request => failedRequests.push({
      url: request.url(),
      error: request.failure()?.errorText || "unknown"
    }));

    const response = await page.goto("http://127.0.0.1:8765/mars-astrobiology-360/", {
      waitUntil: "domcontentloaded",
      timeout: 45000
    });
    if (!response || !response.ok()) {
      throw new Error("Mars page did not load successfully; HTTP " + (response?.status() ?? "no response"));
    }

    const responses = [];
    page.on("response", response => {
      const url = response.url();
      if (response.status() >= 400 || /mars-app|three|OrbitControls|index\.html|favicon/i.test(url)) {
        responses.push({url, status: response.status(), type: response.request().resourceType()});
      }
    });

    let ready = false;
    let waitFailure = "";
    try {
      await page.waitForFunction(() => {
        const canvas = document.querySelector("#mars-canvas");
        return canvas?.dataset.rendererStatus === "created" &&
          canvas?.dataset.marsMesh === "created" &&
          canvas?.dataset.rendered === "true";
      }, null, { timeout: 30000 });
      ready = true;
    } catch (error) {
      waitFailure = error.message;
    }

    const state = await page.evaluate(() => {
      const canvas = document.querySelector("#mars-canvas");
      if (!canvas) return { canvas: false };
      const rect = canvas.getBoundingClientRect();
      const style = getComputedStyle(canvas);
      return {
        canvas: true,
        rendererStatus: canvas.dataset.rendererStatus,
        marsMesh: canvas.dataset.marsMesh,
        rendered: canvas.dataset.rendered,
        width: canvas.width,
        height: canvas.height,
        cssWidth: Math.round(rect.width),
        cssHeight: Math.round(rect.height),
        display: style.display,
        visibility: style.visibility,
        webgl2: !!canvas.getContext("webgl2"),
        bodyClass: document.body.className,
        title: document.title,
        moduleScripts: Array.from(document.querySelectorAll("script")).map(s => ({
          type: s.type || "classic",
          src: s.src || "",
          textStart: s.type === "importmap" ? s.textContent.slice(0, 700) : ""
        }))
      };
    });

    if (!ready || !state.canvas || state.width < 100 || state.height < 100 ||
        state.cssWidth < 100 || state.cssHeight < 100 ||
        state.display === "none" || state.visibility === "hidden" ||
        !state.webgl2 || state.marsMesh !== "created" || state.rendered !== "true") {
      throw new Error("Mars WebGL did not reach its first frame. " + JSON.stringify({
        state,
        waitFailure,
        pageErrors,
        consoleErrors,
        failedRequests,
        responses,
        bodyText: await page.locator("body").innerText().catch(() => "")
      }));
    }
    if (pageErrors.length) {
      throw new Error("JavaScript runtime errors: " + pageErrors.join(" | "));
    }
    const criticalConsoleErrors = consoleErrors.filter(message =>
      /module script|module specifier|content security policy|refused to|three\.module|orbitcontrols|webgl/i.test(message)
    );
    if (criticalConsoleErrors.length) {
      throw new Error("Critical browser errors: " + criticalConsoleErrors.join(" | "));
    }

    await page.screenshot({ path: "/tmp/mars-3d-smoke.png", fullPage: true });
    console.log("Mars WebGL smoke test passed: " + JSON.stringify(state));
    if (failedRequests.length) {
      console.log("Non-fatal request failures (often optional external imagery): " +
        JSON.stringify(failedRequests.slice(0, 8)));
    }
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exit(1);
});
