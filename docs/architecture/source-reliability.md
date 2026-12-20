# Source reliability — phase 2

The source reliability module evaluates the metadata of existing workspace-authorised evidence. It does not fetch source bodies, rate publisher truthfulness or certify facts.

| Connector | Category | Appropriate use |
|---|---|---|
| GDELT | News-index lead | Discover reported stories; index date is not event date |
| Bluesky | Conversation signal | Discover questions, not population sentiment or trend volume |
| arXiv | Unreviewed research lead | Discover research; peer-review status and results require checking |
| World Bank | Official periodic observation | Explore named series, geography, value and year; not live data |

The policy checks provider/kind consistency, HTTP(S) URL syntax, agreement with reported domain and expected fixed HTTPS host for official/academic/social connectors. This is internal consistency, not independent authentication of source material. The module does not make network requests. A date must be timezone-aware and not future-dated; news-index leads use a 14-day window and preprint publication dates use a 90-day window. These are initial editorial heuristics, not universal definitions of freshness. Official observations require a plausible year, finite numerical value, and matching country/indicator path. The World Bank series may be revised and source definitions still require review.

Exact normalized headlines shared across publisher domains flag possible syndication; matching headlines do not prove syndication and different headlines do not prove independence. Counts are reported records, not unique independent sources. The Studio no longer labels distinct domains as independent publishers.

Ranking version opportunity-v2 applies the existing 59-point cap for time-dependent ideas unless qualifying recent lead metadata exists, or a usable indicator exists for data stories. Evergreen and community ideas retain editorial value without factual verification. The assessment is persisted with the ranking snapshot; Watchtower assessments use the current UTC time. Existing scores remain unchanged. No migration, new provider or paid call is necessary.

Limitations: a model can still misidentify an opportunity type or attach irrelevant evidence. Claim-to-source entailment, full-text verification, semantic syndication clustering, publisher-level assessments, source licensing reviews and regional coverage expansion remain future work. High-impact claims require authoritative source review by a human before publication. No claim is marked verified by this module.
