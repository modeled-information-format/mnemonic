import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "astro/config";
import { unified } from "@astrojs/markdown-remark";
import starlight from "@astrojs/starlight";
import starlightLlmsTxt from "starlight-llms-txt";
import remarkRepoLinks from "./src/plugins/remark-repo-links.mjs";

// mnemonic documentation site: Astro + Starlight at the versions the
// organization's style guide pins, with llms.txt and the mif-brand stylesheet.
// Deployed to project Pages at /mnemonic. The pages are the repository's own
// docs/ tree, symlinked under src/content/docs (see src/content.config.ts);
// nothing is copied.
const siteDir = dirname(fileURLToPath(import.meta.url));
const repoRoot = join(siteDir, "..");
const base = "/mnemonic";
const githubRepo = "https://github.com/modeled-information-format/mnemonic";

export default defineConfig({
  site: "https://modeled-information-format.github.io",
  base,
  // docs/ is symlinked into src/content/docs. Without preserveSymlinks, Vite
  // resolves a symlinked file to its real path under the repository root,
  // where the site's node_modules cannot be found.
  vite: { resolve: { preserveSymlinks: true } },
  markdown: {
    // The pages are written to read correctly on GitHub: links between them
    // end in .md and are relative to the file. This plugin turns each into the
    // route the site serves, and a link to a file outside the site into its
    // GitHub address. See src/plugins/remark-repo-links.mjs.
    processor: unified({
      remarkPlugins: [
        [
          remarkRepoLinks,
          {
            repoRoot,
            contentDir: join(siteDir, "src", "content", "docs"),
            base,
            githubRepo,
          },
        ],
      ],
    }),
  },
  integrations: [
    starlight({
      plugins: [starlightLlmsTxt()],
      title: "mnemonic",
      description:
        "A memory store at MIF Level 3, delivered as a plugin: memories are Markdown files with YAML front matter, kept on the filesystem and versioned with git.",
      customCss: ["./src/styles/mif-brand.css"],
      logo: {
        light: "./src/assets/logo-light.svg",
        dark: "./src/assets/logo-dark.svg",
        replacesTitle: true,
      },
      social: [{ icon: "github", label: "GitHub", href: githubRepo }],
      sidebar: [
        { label: "Tutorials", items: [{ autogenerate: { directory: "tutorials" } }] },
        { label: "How-to guides", items: [{ autogenerate: { directory: "how-to" } }] },
        { label: "Reference", items: [{ autogenerate: { directory: "reference" } }] },
        { label: "Explanation", items: [{ autogenerate: { directory: "explanation" } }] },
        {
          label: "Decisions",
          collapsed: true,
          items: [{ autogenerate: { directory: "adr" } }],
        },
        {
          label: "Project",
          items: [
            { label: "README", link: `${githubRepo}#readme` },
            { label: "Changelog", link: `${githubRepo}/blob/main/CHANGELOG.md` },
            { label: "Contributing", link: `${githubRepo}/blob/main/CONTRIBUTING.md` },
            { label: "Security", link: `${githubRepo}/blob/main/SECURITY.md` },
          ],
        },
        {
          label: "MIF ecosystem",
          items: [
            { label: "MIF home", link: "https://modeled-information-format.github.io/" },
            { label: "Ecosystem docs", link: "https://modeled-information-format.github.io/docs/" },
            { label: "mif-rs", link: "https://modeled-information-format.github.io/mif-rs/" },
            { label: "mif-release", link: "https://modeled-information-format.github.io/mif-release/" },
            { label: "mif-retrieval", link: "https://modeled-information-format.github.io/mif-retrieval/" },
            { label: "mif-docs", link: "https://modeled-information-format.github.io/mif-docs-plugin/" },
            { label: "Ontology corpus", link: "https://modeled-information-format.github.io/ontologies/" },
            { label: "Plugin marketplace", link: "https://modeled-information-format.github.io/claude-code-plugins/" },
            { label: "Structured MADR", link: "https://smadr.dev/" },
            { label: "Specification (mif-spec.dev)", link: "https://mif-spec.dev/introduction/" },
          ],
        },
      ],
    }),
  ],
});
