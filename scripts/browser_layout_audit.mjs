#!/usr/bin/env node

// Dependency-free Chromium DevTools product-flow check for a running ChalkTrace app.
// Start Edge/Chrome with --remote-debugging-port=9222, then run this script.

const debugPort = Number(process.argv[2] ?? 9222);
const appOrigin = process.argv[3] ?? "http://127.0.0.1:7777";
const targets = await fetch(`http://127.0.0.1:${debugPort}/json/list`).then((response) => response.json());
const target = targets.find((entry) => entry.type === "page" && entry.url.startsWith(appOrigin));
if (!target?.webSocketDebuggerUrl) throw new Error(`No browser page found for ${appOrigin}`);

const socket = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  socket.addEventListener("open", resolve, { once: true });
  socket.addEventListener("error", reject, { once: true });
});

let nextId = 0;
const pending = new Map();
socket.addEventListener("message", (event) => {
  const message = JSON.parse(event.data);
  if (!message.id || !pending.has(message.id)) return;
  const { resolve, reject } = pending.get(message.id);
  pending.delete(message.id);
  if (message.error) reject(new Error(message.error.message));
  else resolve(message.result);
});

function call(method, params = {}) {
  const id = ++nextId;
  socket.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => pending.set(id, { resolve, reject }));
}

async function evaluate(expression) {
  const result = await call("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description ?? "Browser evaluation failed");
  return result.result.value;
}

const wait = (milliseconds = 180) => new Promise((resolve) => setTimeout(resolve, milliseconds));

async function clickByText(label, selector = "button") {
  const clicked = await evaluate(`(() => {
    const label = ${JSON.stringify(label)};
    const element = [...document.querySelectorAll(${JSON.stringify(selector)})]
      .find((candidate) => candidate.textContent?.replace(/\\s+/g, " ").trim().includes(label));
    if (!element) return false;
    element.click();
    return true;
  })()`);
  if (!clicked) throw new Error(`Could not find ${selector} containing “${label}”`);
  await wait();
}

async function metrics(name) {
  return evaluate(`(() => {
    const viewportWidth = document.documentElement.clientWidth;
    const overflow = [...document.querySelectorAll("body *")]
      .filter((element) => {
        const style = getComputedStyle(element);
        if (style.position === "fixed" || style.display === "none") return false;
        const rect = element.getBoundingClientRect();
        return rect.width > 0 && (rect.left < -1 || rect.right > viewportWidth + 1);
      })
      .slice(0, 8)
      .map((element) => ({
        tag: element.tagName.toLowerCase(),
        className: typeof element.className === "string" ? element.className : "",
        left: Math.round(element.getBoundingClientRect().left),
        right: Math.round(element.getBoundingClientRect().right)
      }));
    return {
      name: ${JSON.stringify(name)},
      heading: document.querySelector("h1")?.textContent?.trim() ?? null,
      viewportWidth,
      documentWidth: document.documentElement.scrollWidth,
      overflow
    };
  })()`);
}

await call("Page.reload", { ignoreCache: true });
await wait(350);
for (let attempt = 0; attempt < 30; attempt += 1) {
  if (await evaluate("Boolean(document.querySelector('h1'))")) break;
  await wait(100);
}

await call("Emulation.setDeviceMetricsOverride", {
  width: 1440,
  height: 1000,
  deviceScaleFactor: 1,
  mobile: false,
  screenWidth: 1440,
  screenHeight: 1000
});
await clickByText("Learn", ".nav-item");

const interactionChecks = {};
await clickByText("It increases because velocity");
await clickByText("Check reasoning");
interactionChecks.gradingFeedback = await evaluate("Boolean(document.querySelector('.feedback'))");
await clickByText("Give me a hint");
interactionChecks.hint = await evaluate("Boolean(document.querySelector('.hint-panel'))");
await clickByText("Lecture 3");
interactionChecks.sourceDialog = await evaluate("Boolean(document.querySelector('.source-drawer[role=dialog]'))");
await clickByText("×", "button[aria-label='Close source']");
await clickByText("Proof verified");
interactionChecks.proofDialog = await evaluate("Boolean(document.querySelector('.proof-drawer[role=dialog]'))");
await clickByText("×", "button[aria-label='Close ProofCard']");
await clickByText("Product tour");
interactionChecks.productTour = await evaluate("Boolean(document.querySelector('.demo-guide'))");
await clickByText("×", "button[aria-label='Close product tour']");

const accessibilityTree = await call("Accessibility.getFullAXTree");
const namedControlRoles = new Set(["button", "link", "radio", "slider", "textbox"]);
const unnamedControls = accessibilityTree.nodes
  .filter((node) => !node.ignored && namedControlRoles.has(node.role?.value))
  .filter((node) => !String(node.name?.value ?? "").trim())
  .map((node) => ({ role: node.role?.value, nodeId: node.nodeId }));
interactionChecks.namedInteractiveControls = unnamedControls.length === 0;

const layouts = [];
layouts.push(await metrics("learn-desktop"));
await call("Emulation.setDeviceMetricsOverride", {
  width: 390,
  height: 844,
  deviceScaleFactor: 1,
  mobile: true,
  screenWidth: 390,
  screenHeight: 844
});
await wait();
layouts.push(await metrics("learn-mobile"));

for (const [label, name] of [
  ["Course map", "map-mobile"],
  ["Build & verify", "build-mobile"],
  ["Evidence trace", "trace-mobile"],
  ["Course studio", "studio-auth-mobile"]
]) {
  await clickByText(label, ".nav-item");
  layouts.push(await metrics(name));
}

await call("Emulation.setDeviceMetricsOverride", {
  width: 320,
  height: 760,
  deviceScaleFactor: 1,
  mobile: true,
  screenWidth: 320,
  screenHeight: 760
});
await wait();
for (const [label, name] of [
  ["Learn", "learn-compact"],
  ["Course map", "map-compact"],
  ["Build & verify", "build-compact"],
  ["Evidence trace", "trace-compact"],
  ["Course studio", "studio-auth-compact"]
]) {
  await clickByText(label, ".nav-item");
  layouts.push(await metrics(name));
}

await clickByText("Evidence trace", ".nav-item");
await clickByText("Challenge assessment claim");
await evaluate(`(() => {
  const textarea = document.querySelector('#challenge-reason');
  const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')?.set;
  setter?.call(textarea, 'The cited source may not support this assessment claim.');
  textarea?.dispatchEvent(new Event('input', { bubbles: true }));
})()`);
await wait();
await clickByText("Run challenge");
for (let attempt = 0; attempt < 20; attempt += 1) {
  if (await evaluate("Boolean(document.querySelector('.challenge-result'))")) break;
  await wait(100);
}
interactionChecks.challengeOutcome = await evaluate("Boolean(document.querySelector('.challenge-result'))");
layouts.push(await metrics("challenge-outcome-compact"));

const failures = [
  ...Object.entries(interactionChecks).filter(([, passed]) => !passed).map(([name]) => `interaction:${name}`),
  ...layouts.filter((layout) => layout.documentWidth > layout.viewportWidth || layout.overflow.length > 0).map((layout) => `layout:${layout.name}`)
];

console.log(JSON.stringify({ interactionChecks, unnamedControls, layouts, failures }, null, 2));
socket.close();
if (failures.length) process.exitCode = 1;
