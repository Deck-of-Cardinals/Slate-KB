# Repository instructions

Work from a separate checkout. Use the repository's designated Git identity and authentication. Keep local credentials, machine paths and personal account identifiers out of commits.

Read config.json, sources.txt, crawler/crawl.py and the workflow before changing ingestion. Preserve normalized source identity, existing mirror paths, exclusions, domain landing pages, the sitemap, and Slate's link and provenance behavior.

Run the regression suite described in MAINTENANCE.md before pushing. For crawler changes, inspect retained and failed sources and validate a candidate against the checked-in inventory. Publish generated content only through the quality-gated workflow. If main advances, fetch and test against its current baseline. Keep failure evidence in the Actions run.
