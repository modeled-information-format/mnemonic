#!/usr/bin/env node
// Checks every link of the built site: each href and src that stays on the
// site must lead to a file in dist/, and each #anchor to an id on that page.
// Links to other sites are not fetched.
//
//   node scripts/check-links.mjs [dist folder]     (after `npm run build`)
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const dist = process.argv[2] ?? join(here, "..", "dist");
const config = readFileSync(join(here, "..", "astro.config.mjs"), "utf8");
const base = /const base = "([^"]+)"/.exec(config)?.[1];
if (!base) {
  console.error("check-links: no `const base` in astro.config.mjs");
  process.exit(2);
}
if (!existsSync(dist)) {
  console.error(`check-links: ${dist} is not there; run \`npm run build\` first`);
  process.exit(2);
}

function htmlFiles(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return htmlFiles(path);
    return entry.name.endsWith(".html") ? [path] : [];
  });
}

const idsOf = new Map();
function ids(file) {
  if (!idsOf.has(file)) {
    const html = readFileSync(file, "utf8");
    idsOf.set(file, new Set([...html.matchAll(/\s(?:id|name)="([^"]*)"/g)].map((m) => m[1])));
  }
  return idsOf.get(file);
}

/** The file that a path on the site is served from, or null. */
function served(path) {
  if (path !== base && !path.startsWith(`${base}/`)) return null;
  const inDist = join(dist, decodeURIComponent(path.slice(base.length)));
  if (existsSync(inDist) && statSync(inDist).isFile()) return inDist;
  const index = join(inDist, "index.html");
  return existsSync(index) ? index : null;
}

const decode = (text) =>
  text.replaceAll("&amp;", "&").replaceAll("&#38;", "&").replaceAll("&#x26;", "&");

const pages = htmlFiles(dist);
const broken = [];
let checked = 0;
for (const page of pages) {
  const html = readFileSync(page, "utf8");
  const route = `${base}/${relative(dist, page).replace(/index\.html$/, "")}`;
  for (const match of html.matchAll(/\s(?:href|src)="([^"]*)"/g)) {
    const link = decode(match[1]);
    if (!link || /^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(link)) continue;
    checked += 1;
    const url = new URL(link, `http://site${route}`);
    const file = served(url.pathname);
    const from = relative(dist, page);
    if (!file) {
      broken.push(`${from}: "${link}" leads to no page`);
    } else if (url.hash.length > 1 && file.endsWith(".html")) {
      const id = decodeURIComponent(url.hash.slice(1));
      if (!ids(file).has(id)) broken.push(`${from}: "${link}" has no anchor #${id} on that page`);
    } else if (file.endsWith("index.html") && !url.pathname.endsWith("/")) {
      broken.push(`${from}: "${link}" should end in a slash`);
    }
  }
}

if (broken.length) {
  for (const line of broken) console.error(line);
  console.error(`\nFAILED: ${broken.length} broken link(s) in ${pages.length} pages`);
  process.exit(1);
}
console.log(`OK: ${checked} links in ${pages.length} pages lead to a page and an anchor that are there`);
