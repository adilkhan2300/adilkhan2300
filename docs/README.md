# Automation & Setup Guide (`@adilkhan2300`)

This profile repository (`adilkhan2300/adilkhan2300`) powers an automated 3D cyberpunk developer dashboard README and an interactive WebGL 3D companion portfolio.

## Repository Layout

- `README.md` — GitHub-compatible futuristic profile dashboard.
- `scripts/generate_profile_assets.py` — Zero-dependency Python 3 generator that fetches live GitHub profile, repository, event, and contribution calendar data and renders self-contained animated SVGs.
- `assets/profile/` — Cached GitHub profile avatar (`avatar.jpg`).
- `assets/animations/` — Animated terminal typing SVG (`typing-intro.svg`).
- `assets/banners/` — Hero identity banner, developer journey timeline, and social cards.
- `assets/stats/` — 3D isometric contribution city (`contribution-city-3d.svg`), 4-card telemetry dashboard (`profile-signal.svg`), clickable project landmark cards (`landmark-1.svg`..`landmark-6.svg`), activity timeline (`activity-timeline.svg`), and live JSON snapshot (`profile-data.json`).
- `.github/workflows/profile-update.yml` — Scheduled twice-daily workflow to refresh all SVG telemetry & stats.
- `.github/workflows/3d-contributions.yml` — Daily workflow combining the custom cyberpunk 3D city generator and `yoshi389111/github-profile-3d-contrib`.
- `docs/index.html` — Optional interactive 3D WebGL / HTML5 Canvas companion portfolio for GitHub Pages.

## Environment Variables & Permissions

Both workflows use GitHub's built-in `secrets.GITHUB_TOKEN` with `permissions: contents: write` — **no personal access token (PAT) or manual secret is required**.

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `GITHUB_TOKEN` | `${{ secrets.GITHUB_TOKEN }}` | Authenticates `api.github.com` requests inside GitHub Actions to prevent rate limiting and allows committing updated SVGs. |
| `GITHUB_USERNAME` | `${{ github.repository_owner }}` (`adilkhan2300`) | Target GitHub handle whose profile, repos, and contributions are visualized. |

## Manual Setup Steps (After Pushing to `adilkhan2300/adilkhan2300`)

1. **Enable Workflow Write Permissions**:
   - Open **Settings → Actions → General → Workflow permissions** in `adilkhan2300/adilkhan2300`.
   - Select **Read and write permissions** and click **Save**.
2. **Run Workflows Manually (Optional Smoke Test)**:
   - Go to the **Actions** tab, select **Profile Telemetry & Stats Update** or **3D Contribution City Update**, and click **Run workflow**.
3. **Enable GitHub Pages for the Interactive 3D Portfolio**:
   - Open **Settings → Pages**.
   - Under **Build and deployment**, choose **Deploy from a branch**, select **`main`** and folder **`/docs`**, and click **Save**.
   - Your interactive 3D Contribution City & Developer HUD will be live at `https://adilkhan2300.github.io/adilkhan2300/`.
4. **Local Preview / Regeneration**:
   ```bash
   python scripts/generate_profile_assets.py
   ```

