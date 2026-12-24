// remark-repo-links: make docs/ pages written for GitHub work on the site.
//
// The pages under docs/ are read in two places. On GitHub a link is relative
// to the file and ends in .md. On the site every page is a directory-style
// route under the base path, so the same link would not resolve. The pages are
// not rewritten; this plugin rewrites the links while the site is built:
//
//   - a link to a page the site serves becomes that page's route;
//   - a link to any other file or folder of the repository becomes its
//     address on GitHub;
//   - a link to something that does not exist is left alone, so the link
//     check over the built site reports it.
//
// It also drops the first-level heading that opens a page, because Starlight
// prints the title from the front matter. Decision records keep theirs: it
// carries the record's number, which the front matter title does not. The
// index of the records, docs/adr/README.md, is an ordinary page.
import { existsSync, readdirSync as readdir, realpathSync, statSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";

const hasScheme = (url) => /^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith("//");

function walk(node, visit) {
  visit(node);
  if (Array.isArray(node.children)) {
    for (const child of node.children) walk(child, visit);
  }
}

const toPosix = (path) => path.split(sep).join("/");

export default function remarkRepoLinks(options) {
  const repoRoot = realpathSync(options.repoRoot);
  const contentDir = resolve(options.contentDir);
  const base = options.base.replace(/\/+$/, "");
  const githubRepo = options.githubRepo.replace(/\/+$/, "");

  // The route of a page, from its path under the content folder. Starlight
  // writes a route in lower case, so docs/adr/ADR-001-title.md is served at
  // adr/adr-001-title/. The site's host tells the two apart.
  function routeFor(contentRelative) {
    const slug = toPosix(contentRelative)
      .replace(/\.mdx?$/, "")
      .replace(/(^|\/)index$/, "")
      .toLowerCase();
    return slug ? `${base}/${slug}/` : `${base}/`;
  }

  // Each page's real path in the repository, mapped to its route. A page
  // reached through a symlink is listed under the file it points to, which is
  // the path a link on GitHub names.
  const routes = new Map();
  function collect(dir) {
    for (const name of readdir(dir)) {
      const path = join(dir, name);
      const stat = statSync(path);
      if (stat.isDirectory()) collect(path);
      else if (/\.mdx?$/.test(name)) {
        routes.set(realpathSync(path), routeFor(relative(contentDir, path)));
      }
    }
  }
  collect(contentDir);

  function rewrite(url, sourceDir) {
    if (!url || hasScheme(url) || url.startsWith("#") || url.startsWith("/")) return url;
    const match = url.match(/^([^?#]*)(.*)$/);
    const [, path, suffix] = match;
    if (!path) return url;
    const target = resolve(sourceDir, decodeURI(path));
    if (!existsSync(target)) return url;
    const real = realpathSync(target);
    const route = routes.get(real);
    if (route) return route + suffix;
    const inRepo = relative(repoRoot, real);
    if (inRepo.startsWith("..")) return url;
    const kind = statSync(real).isDirectory() ? "tree" : "blob";
    return `${githubRepo}/${kind}/main/${toPosix(inRepo)}${suffix}`;
  }

  return function transform(tree, file) {
    const sourcePath = file.path ?? file.history?.[0];
    if (!sourcePath) return;
    // Links are relative to the file as it is in the repository.
    const real = existsSync(sourcePath) ? realpathSync(sourcePath) : resolve(sourcePath);
    const sourceDir = dirname(real);

    walk(tree, (node) => {
      if (node.type === "link" || node.type === "definition") {
        node.url = rewrite(node.url, sourceDir);
      }
    });

    const isDecision = toPosix(relative(repoRoot, real)).startsWith("docs/adr/ADR-");
    const first = tree.children.findIndex((node) => node.type !== "yaml" && node.type !== "toml");
    if (first !== -1 && tree.children[first].type === "heading" && tree.children[first].depth === 1) {
      if (isDecision) {
        // A decision record's own heading carries its number. The page
        // already has one top heading, the title, so this one is kept as a
        // line of bold text and not as a second top heading.
        const heading = tree.children[first];
        tree.children[first] = { type: "paragraph", children: [{ type: "strong", children: heading.children }] };
      } else {
        tree.children.splice(first, 1);
      }
    }
  };
}
