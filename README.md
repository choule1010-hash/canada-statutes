# All Canadian Statute Law — Netlify Starter Kit

This starter kit builds a searchable website covering **federal, provincial, and territorial Acts and Regulations** (~26,000+ instruments) from the open-access [A2AJ Canadian Laws dataset](https://huggingface.co/datasets/a2aj/canadian-laws) and rebuilds monthly on Netlify.

## Setup (Same 3 Steps as Before)
1. **Upload this folder to GitHub** (replace the files in your `canada-statutes` repo, making sure `.github/workflows/monthly-build.yml` is included).
2. **Connect to Netlify** (or let Netlify auto-deploy your updated repo using `netlify.toml`).
3. **Monthly Auto-Updates:** Keep your `NETLIFY_BUILD_HOOK` secret in GitHub (**Settings -> Secrets and variables -> Actions**).

> **Note on build time:** Because this pulls ~26,000+ laws across Canada, the first Netlify build can take several minutes. If you ever hit Netlify's free 15-minute build limit, add an environment variable `LIMIT_LAWS = 5000` in Netlify (**Project configuration -> Environment variables**) to cap the build size, or run the build in GitHub Actions.

> **Note on search memory:** Pagefind builds its search index in memory, and indexing the full text of every statute (~1 GB) runs the build out of memory. Each page therefore shows its complete text, but only the title, citation and the first 1,000 characters of the statute are full-text searchable. To change this, set the `INDEX_CHARS` environment variable in Netlify. Higher values use much more build memory: 3,000 characters needs roughly 3.7 GB.
