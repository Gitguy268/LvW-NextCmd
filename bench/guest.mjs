// Serve a TabShell build with the updated Alpine image at localhost:18631.
import assert from "node:assert/strict";
import { chromium } from "playwright";

const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM,
  args: ["--enable-unsafe-swiftshader", "--disable-background-timer-throttling", "--disable-renderer-backgrounding"],
});
try {
  const page = await browser.newPage();
  await page.routeWebSocket(/^wss:/, () => {});
  await page.goto("http://127.0.0.1:18631/");
  await page.waitForFunction(() => window.tabshell?.term);
  await page.evaluate(() => {
    const { term } = window.tabshell;
    window.prompts = [];
    term.parser.registerOscHandler(7777, data => {
      if (data.startsWith("next;")) window.prompts.push(data);
      return false;
    });
    window.ghost = () => document.querySelector(".xterm-screen > span").textContent;
    term.focus();
  });
  assert.equal(await page.isChecked("#nextcmd"), false);
  await page.setInputFiles("#nextcmd-file", "out/nextcmd-int8.onnx");
  await page.evaluate(() => window.tabshell.term.focus());
  await page.waitForFunction(() => window.prompts.length, undefined, { timeout: 900000 });
  console.log("Guest prompt", await page.evaluate(() => window.prompts.at(-1)));
  await page.waitForFunction(() => window.ghost(), undefined, { timeout: 15000 });
  await page.keyboard.type("git st", { delay: 100 });
  await page.waitForFunction(() => window.ghost() === "atus", undefined, { timeout: 15000 });
  const result = await page.evaluate(async () => {
    const { term } = window.tabshell;
    const times = [];
    for (let i = 0; i < 105; i++) {
      const expected = i % 2 ? "atus" : "tus";
      const start = performance.now();
      term.input(i % 2 ? "\x7f" : "a", true);
      do {
        await new Promise(resolve => requestAnimationFrame(resolve));
      } while (window.ghost() !== expected && performance.now() - start < 500);
      if (i >= 5) times.push(window.ghost() === expected ? performance.now() - start : Infinity);
    }
    times.sort((a, b) => a - b);
    return { n: times.length, p50: times[49], p95: times[94], misses: times.filter(n => !isFinite(n)).length };
  });
  console.log(result);
  assert.equal(result.misses, 0);
  await page.keyboard.press("ArrowRight");
  await page.waitForFunction(() => {
    const b = window.tabshell.term.buffer.active;
    return b.getLine(b.baseY + b.cursorY).translateToString(true).endsWith("git status") && !window.ghost();
  });
  await page.keyboard.press("Control+u");
  await page.keyboard.type("false");
  await page.keyboard.press("Enter");
  await page.waitForFunction(() => window.prompts.at(-1).startsWith("next;1;") && window.ghost());
  await page.keyboard.press("Escape");
  assert.equal(await page.evaluate(() => window.ghost()), "");
  await page.evaluate(() => document.querySelector("#nextcmd").click());
  assert.equal(await page.textContent("#nextcmd-status"), "Off");
  console.log("Accepted without executing, saw status 1, dismissed and disabled suggestions.");
} finally {
  await browser.close();
}
