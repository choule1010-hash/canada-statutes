# Canadian Federal Statute Law — Netlify Starter Kit

This starter kit builds a searchable website of all consolidated Canadian federal Acts and Regulations from the Department of Justice Canada (`justicecanada/laws-lois-xml`) and automatically rebuilds it every month on Netlify.

## Setup in 3 Steps (No Coding Required)

### 1. Upload this folder to GitHub
1. Create a free account at [github.com](https://github.com) if you don't have one.
2. Click **+** (top right) -> **New repository**, name it `canada-statutes`, and click **Create repository**.
3. Click **uploading an existing file**, drag all files and folders from this unzipped folder (including the hidden `.github` folder!) into the browser, and click **Commit changes**.

### 2. Connect the repository to Netlify
1. Log in to [app.netlify.com](https://app.netlify.com).
2. Click **Add new site** -> **Import an existing project** -> **Deploy with GitHub**.
3. Select your `canada-statutes` repository and click **Deploy site**.
   - Netlify automatically reads `netlify.toml`, downloads the official Justice Canada XML files, generates the HTML pages, builds the Pagefind search index, and publishes the site.

### 3. Enable Monthly Auto-Updates
1. In Netlify, open your site and go to **Site settings -> Build & deploy -> Build hooks**.
2. Click **Add build hook**, name it `Monthly Sync`, and copy the generated URL.
3. In your GitHub repository, go to **Settings -> Secrets and variables -> Actions -> New repository secret**.
4. Name it `NETLIFY_BUILD_HOOK`, paste the Netlify URL as the value, and click **Add secret**.

Done! GitHub Actions will now trigger a fresh Netlify rebuild on the 1st of every month (`0 0 1 * *`). You can also trigger a rebuild anytime in GitHub under **Actions -> Monthly Statute Rebuild -> Run workflow**.
