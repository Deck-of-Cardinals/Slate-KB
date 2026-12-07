# Slate-KB handoff

Slate ingests simplified HTML beneath the existing GitHub Pages base in config.json. Each source domain has a landing page. Mirrored links use absolute Pages URLs. Original-source provenance is plain text. External links follow the keep_source_links setting.

The maintenance upgrade started at commit 60b9d4f. Ubuntu 24.04 and exact direct Python pins were already present. The historical manifest had 244 rows, including repeated redirect destinations and one previously retained page. The upgrade accepts that manifest and preserves its published paths. Redirect aliases accumulate as sources are observed on successful crawls. Before an alias has been observed, an unavailable redirect cannot always be matched to a previous destination.

Use MAINTENANCE.md to rehearse a refresh and diagnose failures. Check the live manifest's generated_at, per-source status, and Pages deployment after changes. Compare the manifest and source list before treating a retained page as obsolete. Keep source additions, exclusions and any intentionally removed public URLs explicit in review.

The mirror carries source content as observed. Browser rendering and text-size checks cannot establish semantic correctness. Interactive-only tools, image-only documents and unavailable transcripts require source-specific review. The freshness check depends on GitHub Actions scheduling and public Pages availability.
