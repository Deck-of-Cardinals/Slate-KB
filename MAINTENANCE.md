# Maintaining the Slate mirror

The refresh workflow runs on Sunday at 04:17 America/New_York, on relevant pushes to main, and by manual dispatch on main. It uses Ubuntu 24.04, Python 3.12 and the Chromium build matched to the pinned Playwright package. Dependabot proposes monthly Python and Actions updates. Review updates together with the browser regression test.

## Test and refresh

From the checkout, install `python -m pip install -r requirements.txt` and `python -m playwright install chromium`. On Ubuntu use `python -m playwright install --with-deps chromium`. Run `python -m unittest discover -s tests -v`. For a local rehearsal, copy the complete tracked mirror to a scratch directory and run `python crawler/crawl.py --output <scratch-directory>` using the repository root as the working directory.

The crawler builds a temporary candidate from the baseline. A rejected crawl exits nonzero before copying any candidate files back. An accepted run copies changed files. Use a single writer per local output directory. A local filesystem interruption during this last copy can require restoring the directory from Git.

## Publication checks

The crawl preserves existing source paths, retains pages missed by discovery, and reports stale sources. A missing baseline file, unknown page file, invalid manifest, exhausted crawl limit, newly failed source without a copy, loss of more than half a source's extracted text, or refresh coverage below 90% of prior pages blocks publication. A run also needs at least one fresh page. Review source changes before adjusting thresholds. An intentional removal, including a new exclusion affecting an existing page, requires a reviewed inventory and link update.

The manifest distinguishes the last fetched content from a failed attempt. For legacy stale records the last successful fetch time can be unknown. Per-page HTML retains its previous timestamp while its content and links stay identical. Use the manifest for the latest accepted check. Unsupported playlists, interactive Power BI content and unavailable transcripts can have no static copy. Scanned PDFs require extractable text.

## Operations

Inspect the first failed Actions step and crawl diagnostics. HTTP GETs retry eligible transient failures up to twice. A 403 or sparse response may use Chromium. Job and crawl timeouts bound the entire run. A non-fast-forward push stops deployment. Start a new refresh from current main after reviewing the competing change. Avoid force-pushing generated output.

The daily freshness workflow reads the public manifest and fails once its age exceeds nine days. It lists stale sources as warnings. GitHub Actions provides run logs and failure notifications according to each maintainer's notification settings. Check both the refresh and freshness workflows after a Pages failure. The checked-in manifest can be newer than the live deployment if deployment failed after the Git push.

For recovery, identify the last good snapshot in Git history and compare its public paths, manifest, sitemap and content before restoring through a reviewed commit. Re-run the workflow from the repaired main branch and verify the live manifest and an affected page.
