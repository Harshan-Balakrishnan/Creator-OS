# Global and regional intelligence — Phase 3

## Scope

This increment improves the existing four-source research system. It does not add a new live provider or claim exhaustive global data.

- A bounded 24-query plan rotates across all configured topics, up to 10 region labels and all 12 selected research languages. It interleaves source families and uses a maximum of three evidence records per query; provider and topic ordering rotate with the count of completed runs. This reduces starvation compared with exhausting the daily budget on the first region and three languages. Daily limits, opt-in controls and arXiv rate limiting remain in place. This is not a guarantee of visiting every combination in a single scan; empty results, source failures and daily caps affect coverage. Bluesky fetches at most 100 public posts per query and retains only aggregate metadata.
- World Bank uses a moving seven-year request range. Explicit market matches are prioritised, broad global aggregates included only when selected, and unmatched local labels do not silently fall back to the world indicator. Matching uses exact normalised labels and a deliberately limited alias dictionary.
- Coverage separates configured research scope from creator audience markets. The 30-day view counts recently seen stored records (not recent events). Publisher location, indicator geography and source-language labels are separately described and never equated to audience geography. Global is an unfiltered scope, not an achieved coverage state.
- Idea prompts receive market context derived from the supplied research metadata. They must distinguish local adaptation from locally supported evidence. This does not enforce claim-level relevance or establish representative audience demand.

## Operational boundaries

No new migrations, subscriptions, paid calls or publishing rights are introduced. Existing lifetime coverage remains available. City-level or arbitrary-region resolution, systematic query translation, full country taxonomy, market-specific provider expansion, per-query attempt/empty-result telemetry and live connector validation remain future work. Source-language metadata may reflect provider/request language rather than verified article language. The rotation is a bounded sampling strategy, not empirical evidence that a region is covered.
