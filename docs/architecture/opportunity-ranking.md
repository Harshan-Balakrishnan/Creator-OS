# Global Intelligence — opportunity ranking increment

## Decision

Build on the existing four-family Watchtower and profile-driven idea workflow, rather than duplicating connectors. Prioritise audience need, creator fit, original angles and practical value. Use geography, language, culture, platform, safety and production constraints as contextual lenses. The remaining lenses are applied when relevant.

The scoring version is `opportunity-v1`. Rank ideas within a generation batch:

| Component | Weight | Basis |
|---|---:|---|
| Creator relevance | 35% | Model estimate from workspace profile |
| Audience value | 25% | Model estimate of concrete audience benefit |
| Original angle | 25% | Model estimate relative to supplied creator history |
| Timeliness | 10% | Editorial estimate, with source-type restrictions |
| Feasibility | 5% | Low / medium / high effort mapped to 100 / 60 / 25 |

These are initial editorial weights, not empirically calibrated forecasts. Model confidence is retained for backwards compatibility but no longer drives priority. Platform, format and language preferences remain hard filters. Exact and conservative lexical near-duplicate titles are filtered against recent briefs, drafts, previous ideas and the current batch; semantic similarity and worldwide originality are not verified.

## Evidence policy

Only workspace-authorised evidence IDs accepted by the API contribute to the source-type gate. Source counts do not raise the score. News and preprints are discovery leads; the presence of a lead does not verify a factual claim. Social samples are useful for community questions but cannot independently establish current factual trends. World Bank observations are historical/periodic and cannot unlock a current-event ranking; a data-story candidate needs official-data evidence and receives no timeliness points. Time-dependent candidates lacking the required source type are capped at 59/100. Unsourced evergreen ideas and community questions may rank highly as editorial concepts but are explicitly not fact-verified. Human review and independent authoritative sources are necessary before factual claims, particularly in health, legal, financial and policy content.

The assessment, version, components, weights, evidence kinds, cap and verification state are persisted in existing idea metadata; historical ideas are not silently rescored. The Studio and API expose the new assessment. No migration or new external service is required.

## Remaining work

- Independent claim-level evidence verification, source registry quality review, source dates and coverage diagnostics; no claim that GDELT, Bluesky, arXiv or World Bank provides exhaustive global coverage.
- Region/language-specific source discovery, syndicated-story clustering and permissioned search/platform trend integrations.
- Semantic content-gap and duplicate detection; evaluate multilingual and cross-language cases.
- Automated ranking evaluation using creator feedback, real audience outcomes (where authorised), and risk-specific editorial review.
- Live provider and full deployment verification. No automatic publishing, paid API calls or account access changes are introduced by this increment.
