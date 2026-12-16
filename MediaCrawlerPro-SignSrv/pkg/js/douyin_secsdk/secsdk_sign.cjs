// -*- coding: utf-8 -*-
// Copyright (c) 2025 relakkes@gmail.com
//
// This file is part of MediaCrawlerPro-SignSrv project.
// Repository: https://github.com/MediaCrawlerPro/MediaCrawlerPro-SignSrv
// GitHub: https://github.com/NanmiCoder
// Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
//
// 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
// 1. 不得用于任何商业用途。
// 2. 使用时应遵守目标平台的使用条款和robots.txt规则。
// 3. 不得进行大规模爬取或对平台造成运营干扰。
// 4. 应合理控制请求频率，避免给目标平台带来不必要的负担。
// 5. 不得用于任何非法或不当的用途。
//
// 详细许可条款请参阅项目根目录下的LICENSE文件。
// 使用本代码即表示您同意遵守上述原则和LICENSE中的所有条款。
//
// ---------------------------------------------------------------------------
// 抖音 Web 端 SecSDK 加签：生成 uifid / timestamp / x-secsdk-web-signature。
//
// 做法：在 Node 中用 jsdom 构造浏览器环境，加载随抖音网页下发的 SecSDK 脚本，
// 调用其公开的 window.use("webSignUrl")(url) 得到签名后的 URL 与请求头。
// jsdom 已打包为同目录的 jsdom_bundle.cjs，运行时只需要 Node，不需要 npm install。
//
// CLI:
//   node secsdk_sign.cjs '{"url":"https://...","uifid":"...","user_agent":"..."}'
//   或从 stdin 读取同样的 JSON。
// 输出: {"url":"...","headers":{...}}
//
// 仅用于学习与研究，禁止商用。
// ---------------------------------------------------------------------------

"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");
const crypto = require("crypto");

// jsdom 打包产物会读取默认样式表；这里补一个空内容，避免依赖资源文件。
const _origReadFileSync = fs.readFileSync;
fs.readFileSync = function (p, ...args) {
  try {
    if (typeof p === "string" && p.replace(/\\/g, "/").endsWith("default-stylesheet.css")) {
      return "";
    }
  } catch (e) {}
  return _origReadFileSync.call(fs, p, ...args);
};

const { JSDOM } = require("./jsdom_bundle.cjs");

const DEFAULT_UA =
  "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 " +
  "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36";

const SECSDK_FILES = [
  "pre-build-util.js",
  "runtime_bundler_34_v2.js",
  "webmssdk.es5.js",
  "sdk-glue.js",
  "bdms.js",
];

function defineValue(obj, key, value) {
  try {
    Object.defineProperty(obj, key, { value, configurable: true, writable: true });
  } catch (e) {}
}

function createEnvironment(opts) {
  const userAgent = opts.userAgent || DEFAULT_UA;
  const uifid = opts.uifid || "";
  const href = opts.href || "https://www.douyin.com/";

  const dom = new JSDOM("<!doctype html><html><head></head><body></body></html>", {
    url: href,
    referrer: "https://www.douyin.com/",
    runScripts: "outside-only",
    pretendToBeVisual: true,
  });
  const w = dom.window;

  defineValue(w.navigator, "userAgent", userAgent);
  defineValue(w.navigator, "appVersion", userAgent.replace(/^Mozilla\//, ""));
  defineValue(w.navigator, "platform", "MacIntel");
  defineValue(w.navigator, "vendor", "Google Inc.");
  defineValue(w.navigator, "hardwareConcurrency", 18);
  defineValue(w.navigator, "deviceMemory", 32);
  defineValue(w.navigator, "webdriver", false);
  defineValue(w.navigator, "languages", ["zh-CN", "zh"]);
  defineValue(w.navigator, "language", "zh-CN");

  // 让 douyin.js 的 `window = global` 正常执行。
  defineValue(w, "global", w);

  // 后续脚本探测的 Node 内置全局（与浏览器 fetch 行为一致）。
  for (const key of ["Request", "Response", "Headers", "fetch", "AbortController", "FormData", "Blob", "WebSocket"]) {
    if (globalThis[key]) defineValue(w, key, globalThis[key]);
  }

  // 页面级数据：webSignUrl 从这里读取 uifid。
  w.SSR_RENDER_DATA = { app: { odin: { user_id: uifid } } };
  w.RENDER_DATA = { app: { odin: { user_id: uifid } } };
  w._secsdk_uifid = uifid;
  w.__ac_referer = "https://www.douyin.com/";
  w.__ac_nonce = "0";

  for (const c of [
    "s_v_web_id=verify_mvq4tmun_QdswOJGD_jQt7_4n1X_9CeB_NssfFwcUIMxe",
    "ttwid=1%7Cx",
  ].concat(uifid ? ["UIFID=" + uifid] : [])) {
    try {
      w.document.cookie = c + "; path=/";
    } catch (e) {}
  }

  // 运行时引用 CryptoJS.MD5。
  if (!w.CryptoJS) {
    w.CryptoJS = {
      MD5: (s) => ({ toString: () => crypto.createHash("md5").update(String(s)).digest("hex") }),
    };
  }

  // runtime_bundler 会 querySelector 这个 script 标签。
  const scriptEl = w.document.createElement("script");
  scriptEl.setAttribute("src", "https://lf-security.bytegoofy.com/obj/security-secsdk/runtime_bundler_34_v2.js");
  scriptEl.setAttribute("project-id", "douyin_web");
  scriptEl.setAttribute("custom-report-host", "");
  w.document.head.appendChild(scriptEl);
  Object.defineProperty(w.document, "currentScript", { get: () => scriptEl, configurable: true });

  const ctx = dom.getInternalVMContext();
  const baseDir = __dirname;
  for (const name of SECSDK_FILES) {
    const fp = path.join(baseDir, name);
    try {
      vm.runInContext(fs.readFileSync(fp, "utf8"), ctx, { filename: fp });
    } catch (e) {
      e.message = "[" + name + "] " + e.message;
      throw e;
    }
  }

  return w;
}

let _env = null;
let _envKey = "";

function getEnv(opts) {
  const key = (opts.uifid || "") + "|" + (opts.userAgent || "") + "|" + (opts.href || "");
  if (!_env || _envKey !== key) {
    _env = createEnvironment(opts);
    _envKey = key;
  }
  return _env;
}

/**
 * 为 URL 追加 uifid / timestamp / x-secsdk-web-signature。
 * @param {{url:string, uifid:string, userAgent?:string, href?:string}} opts
 * @returns {{url:string, headers:Object<string,string>}}
 */
function signUrl(opts) {
  if (!opts || !opts.url) throw new Error("url is required");
  const env = getEnv(opts);
  const fn = env.use && env.use("webSignUrl");
  if (typeof fn !== "function") {
    throw new Error("webSignUrl is unavailable in SecSDK runtime");
  }
  let lastErr = null;
  // 首次调用可能因运行时懒初始化而失败，多试几次。
  for (let i = 0; i < 6; i++) {
    try {
      const res = fn(opts.url);
      if (res && res.url && res.url !== opts.url) {
        return { url: res.url, headers: res.headers || {} };
      }
    } catch (e) {
      lastErr = e;
    }
  }
  if (lastErr) throw lastErr;
  throw new Error("webSignUrl returned no signature");
}

async function main() {
  let raw = process.argv[2];
  if (!raw) {
    raw = await new Promise((resolve) => {
      let data = "";
      process.stdin.setEncoding("utf8");
      process.stdin.on("data", (c) => (data += c));
      process.stdin.on("end", () => resolve(data));
    });
  }
  const input = JSON.parse(raw || "{}");
  const result = signUrl({
    url: input.url,
    uifid: input.uifid || "",
    userAgent: input.user_agent || input.userAgent || "",
    href: input.href || undefined,
  });
  // 等 stdout 落盘后再退出，避免管道场景下输出被截断。
  process.stdout.write(JSON.stringify(result), () => process.exit(0));
}

module.exports = { signUrl, createEnvironment };

if (require.main === module) {
  main().catch((e) => {
    process.stdout.write(
      JSON.stringify({ error: String((e && e.message) || e) }),
      () => process.exit(1)
    );
  });
}
