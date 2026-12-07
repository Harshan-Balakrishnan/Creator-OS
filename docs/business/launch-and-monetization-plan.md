# Creator OS — Business Launch and Monetisation Plan

**Founder / product creator:** Harshan Balakrishnan  
**Status:** Working strategy draft — validate with customers before publishing prices or committing to a launch date  
**Primary objective:** Build a dependable product that customers use repeatedly and are willing to pay for.

## 1. The business problem to solve

Creator OS should not compete only on the number of AI features. The strongest initial problem hypothesis is:

> Solo creators and small businesses know what they want to say, but struggle to turn their ideas into consistent, on-brand social content in the language and format their customers understand.

The product should make that workflow easier through:
- Voice-first idea capture, with typed input always available.
- Natural English, Sinhala and Tamil content workflows.
- Workspace-specific brand memory.
- Useful first drafts for Facebook posts, carousels and short-video scripts.
- Transparent fact-check reminders and source evidence where research is used.
- A private review and approval stage before anything is published.

The initial wedge should be small businesses and solo creators who primarily use Facebook and need help creating content consistently. Agencies are a later expansion segment because they need multi-brand management, team roles, client approvals and higher support expectations.

This is a hypothesis, not proven product-market fit. Do not build the whole global social-media operating system before validating this first workflow.

## 2. Positioning

**Working positioning:** "A voice-first, multilingual content workspace that remembers your brand and helps you turn everyday ideas into thoughtful social content — with you in control."

Potential differentiators to validate:
1. Natural Sinhala and Tamil output quality, not just a language dropdown.
2. Voice-first workflows for people who find typing or marketing terminology difficult.
3. Brand memory that consistently shapes drafts.
4. Evidence-aware research and visible fact-check notes rather than confident-sounding unsupported claims.
5. Human approval as a permanent product rule.

Do not claim that Creator OS monitors everything happening worldwide, guarantees viral content, guarantees revenue, or publishes perfectly without review. The current Watchtower uses a limited news-index source and must be described honestly.

## 3. Competitive snapshot

Public pricing pages reviewed on 8 December 2026:

| Product | Public plan examples | What this means for Creator OS |
| --- | --- | --- |
| Buffer | Free plan for up to 3 channels; Essentials shown at USD 5/month per channel on annual billing; Team shown at USD 10/month per channel | A low-cost publishing and planning baseline exists. Competing only on scheduling will be difficult. |
| Predis.ai | Its published help article lists Core at USD 32/month, Rise at USD 79/month and Enterprise at USD 249/month; promotional pricing can vary | AI image/video generation, brands, credits and publishing are established paid categories. Do not compare promotional prices as permanent list prices. |

Sources:
- Buffer pricing: https://buffer.com/pricing
- Predis.ai pricing: https://predis.ai/pricing/
- Predis.ai plan help: https://help.predis.ai/knowledgebase/en/article/predisai-pricing-plans?category=Payments-Related-Queries

The competitor pages change over time. Recheck prices and feature limits before using them in public sales material.

## 4. Initial customer validation

Before investing in advanced automation, recruit a small private pilot:
- 5–10 Sri Lankan small businesses or solo creators.
- Prefer customers who already post on Facebook at least weekly.
- Include English, Sinhala and Tamil workflows.
- Ask each pilot user to complete a real weekly content task, not just click around a demo.

Interview questions:
- How do you currently decide what to post?
- How long does one post or carousel take from idea to final version?
- Which language do you actually publish in?
- What is hardest: ideas, writing, design, consistency, research or scheduling?
- What would make you trust an AI-generated draft?
- Which parts must remain under your approval?
- What do you currently pay for marketing, design or social tools?
- Would you pay for this after using it for two weeks? What exact task would justify the payment?

Do not count compliments, sign-ups or free usage as proof of willingness to pay. Stronger evidence is repeated weekly use, customer referrals and a paid renewal.

## 5. MVP scope for the first paying customers

### Must work before charging
- Secure registration and login, verified email and reliable account recovery.
- Workspace and brand profile isolation.
- Brand-aware AI text generation in English, Sinhala and Tamil, evaluated by native speakers.
- Draft history, edit and copy/export.
- Clear disclosure of AI processing and fact-check reminders.
- Usage limits, transparent quota display and internal cost monitoring.
- Privacy policy, terms, cancellation/refund terms and a support contact.
- Reliable backups, deletion process, error monitoring and a documented incident procedure.
- A customer onboarding flow that helps a new user reach a useful first draft quickly.

### Later, after the first workflow is validated
- Facebook OAuth and publishing only after Meta review, required permissions and business eligibility checks.
- Content calendar and approval collaboration.
- Image generation and asset library with provenance/rights controls.
- Video generation and voice output.
- Additional social platforms.
- Agency multi-brand workflows and client workspaces.
- More intelligence sources and source-quality evaluation.

Never make publishing autonomous by default. Every external publication must require explicit approval.

### Facebook / Meta release gate

Meta's current Page Feed publishing documentation requires a Page access token, the `pages_manage_posts`, `pages_read_engagement` and `pages_show_list` permissions, and a person who can perform the Page's `CREATE_CONTENT` task. The permissions and access model must be verified against the current Graph API version before implementation.

Because Creator OS is intended to serve other businesses, Meta's Tech Provider rules are a separate gate: a business-claimed app may require Tech Provider verification before it can serve non-app-role customers, and the relevant permissions still require Advanced Access through App Review. This is not the same as simply creating a Meta developer app.

Official references:
- Page Feed publishing requirements: https://developers.facebook.com/docs/graph-api/reference/page/feed/
- Tech Provider verification: https://developers.facebook.com/docs/development/release/tech-providers/

Plan for screencast evidence, test Pages, reviewer instructions, privacy disclosures, token revocation and data deletion. Do not promise automatic Facebook publishing until Meta has granted the necessary access.

## 6. Pricing hypotheses — not approved prices

Do not publish these prices until interviews and a cost test support them.

| Tier hypothesis | Customer | Included usage hypothesis |
| --- | --- | --- |
| Free | New users testing the workflow | 5 AI drafts/month, 1 brand, manual copy/export |
| Creator | Solo creator or freelancer | 60 AI drafts/month, 1 brand, brand memory and saved versions |
| Business | Small business | 200 AI drafts/month, up to 3 brands, small team and approval workflow |
| Agency | Marketing service provider | 600 AI drafts/month, multiple client brands, team roles and approval history |

Possible first paid price-test bands:
- Creator: USD 8–12/month.
- Business: USD 19–29/month.
- Agency: USD 49–99/month.

These are test ranges, not market facts or a final price list. Test monthly and annual willingness to pay with real users. Keep AI usage metered; avoid unlimited-generation promises until actual costs and abuse patterns are measured.

Revenue should come from subscriptions with clear monthly allowances. Add-on credits can be considered later for occasional high usage. Do not charge for features that are not operational.

## 7. Sri Lanka payment considerations

PayHere is a plausible local gateway to investigate, but account approval, plan eligibility and bank arrangements must be confirmed directly.

According to PayHere's published knowledge base:
- LITE has no monthly fee and a 3.3% processing fee, but supports one-time payments only, with limits of LKR 50,000 per payment and LKR 200,000 per month.
- PLUS is listed at LKR 3,990/month with a 2.99% processing fee and supports recurring subscriptions; its published limits are LKR 250,000 per payment and LKR 3,000,000 per month.
- PREMIUM is listed at LKR 9,990/month with a 2.69% fee, recurring billing and higher limits.
- USD payouts require a registered Sri Lankan business entity and a Seylan USD/BFC bank account. PayHere publishes separate USD-plan fees and limits.

Sources:
- PayHere plans and limits: https://support.payhere.lk/limits-and-fees
- PayHere merchant application: https://support.payhere.lk/application-process
- PayHere USD payouts: https://support.payhere.lk/usd-payouts
- PayHere recurring API: https://support.payhere.lk/api-%26-mobile-sdk/recurring-api

Practical sequence:
1. Validate the product with free/private pilot users first.
2. Confirm the appropriate business registration, bank account and merchant eligibility.
3. If starting with one-time paid pilots, compare the Lite plan's limits and fees.
4. If recurring subscriptions are required, confirm Plus eligibility and current charges before integrating.
5. For international USD settlement, verify the business-entity and Seylan BFC requirements directly with PayHere and the bank.

Payment webhooks must be verified server-side, processed idempotently and stored in an auditable subscription ledger. Never trust a browser redirect as proof that a payment succeeded. Do not store card details.

## 8. AI and infrastructure cost controls

- Keep provider keys in encrypted server-side secret storage.
- Use a separate OpenAI project/service identity for Creator OS rather than a personal key.
- ChatGPT Plus and OpenAI API billing are separate. A Plus subscription does not automatically fund Creator OS API calls; set up and monitor the API organisation's billing separately.
- Set project spend alerts and a hard spending limit before enabling customer generation.
- Track model, input tokens, output tokens, failed attempts and workspace usage.
- Set plan quotas from measured cost per successful draft, not guesses.
- Review the cost of research polling, image/video generation, object storage, database, Redis, hosting, email and payment processing.
- Do not promise unlimited AI use.
- Keep a staging environment separate from production.

OpenAI production guidance: https://developers.openai.com/api/docs/guides/production-best-practices  
OpenAI API pricing: https://developers.openai.com/api/docs/pricing

## 9. Metrics that determine whether the business is working

Track weekly:
- Activation: percentage of new accounts that save a brand profile and generate their first draft within 24 hours.
- Time to first useful draft.
- Draft acceptance rate and the amount of editing required before use.
- Weekly active workspaces.
- 7-day and 30-day returning workspace rate.
- Drafts generated per active paid workspace.
- AI cost per generated draft and per paying workspace.
- Gross margin after AI, hosting, payment fees and support.
- Free-to-paid conversion.
- Paid renewal and cancellation reasons.
- Support tickets and generation failures.

A high signup count with low repeat use is not product-market fit.

## 10. First 30-day execution sequence

### Days 1–7: Make the core workflow reliable
- Provision the API, PostgreSQL and Redis/worker services.
- Configure OpenAI secrets and spending limits.
- Run the full registration, workspace, brand-memory and draft-generation tests.
- Review English, Sinhala and Tamil samples with native speakers.
- Add privacy, terms, support and deletion/cancellation processes.

### Days 8–14: Private pilot
- Invite 5–10 real users.
- Observe real tasks and note where they stop or edit heavily.
- Fix reliability, onboarding and draft quality before adding more features.
- Collect explicit feedback and permission before using any customer example publicly.

### Days 15–21: Validate willingness to pay
- Offer a small number of paid pilot subscriptions with clear terms.
- Compare two or three price points.
- Track actual AI and support cost per customer.
- Interview users who stop using the product.

### Days 22–30: Decide whether to expand
- Continue only if users return and at least some are willing to pay.
- Refine the first customer segment and pricing.
- Prioritise the next feature based on observed user demand.
- Do not start a broad paid marketing campaign before retention and unit economics are understood.

## 11. Current launch blockers

- Backend host, managed PostgreSQL and Redis are not yet connected to the Vercel preview.
- OpenAI API key and approved spend limit are not configured.
- The AI generation adapter has automated tests but no live provider call has been made.
- The current application does not have subscriptions or payment webhooks.
- Email verification and password recovery are not complete.
- Facebook OAuth and publishing are not connected or approved.
- Privacy export/deletion, production backups, monitoring and incident response remain incomplete.

**Commercial rule:** Keep the preview private. Do not collect customer payments or promise production reliability until the blockers above are resolved and the release checklist is signed off.
