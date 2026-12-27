# Attribution by business type (e-commerce and lead generation)

The upstream file had two more playbooks (B2B SaaS, and blended product-led with sales). They were removed, together with the account-level, CRM and enrichment advice that went with them. Pick the playbook from the client card.

---

## Ecommerce / DTC (short cycle, self-serve)

**Shape of the problem:** journeys are fast (minutes to a few days), high-volume, and almost entirely digital and self-serve. Budget concentrates in paid social + paid search + email/SMS. The conversion is a purchase you fully control (your checkout or a hosted one). The dominant lie is **platform over-attribution** — Meta and Google each claiming the same sales.

### The DTC playbook

1. **Source of truth = the system that holds paid orders** (the store backend or payments system; the owner or the task names it, and an analytics event copy is not automatically the order ledger: say `unknown` until it is named): the count of actual orders. Platform-reported conversions get de-duped *against* that total; they never define it and are never summed.
2. **Distrust platform ROAS by default.** Post-iOS ATT, platforms model and estimate conversions, count view-through, and use generous windows — reported ROAS runs well above incremental ROAS. Use it for in-platform optimization (it's fine for the algorithm) but not for cross-channel budget truth.
3. **Last-touch is defensible for quick-turn, impulse SKUs** — the closing click really is most of the story for a $30 impulse buy. It gets dangerous as consideration lengthens (higher AOV, considered purchases), where it over-credits retargeting and branded search.
4. **MMM once spend is material.** When you're spending real money across paid social, search, and offline (podcasts, TV, influencers, OOH), MMM is how you allocate — it's the only paradigm that sees the untrackable channels and the saturation curves. Below ~six figures/month of blended spend, MMM is overkill; good UTMs + a survey do more.
5. **Incrementality on your biggest channels — especially the "always credited" ones.** Geo-holdouts and on/off tests earn their keep on retargeting, branded search, and Meta prospecting, which platform reporting flatters most. Incremental CPA (spend ÷ *incremental* orders) is the number that should move budget. (See `measurement-paradigms.md`. Running a holdout changes live campaigns: that is a plan for `analytics-write` and the Google Ads department, never an action taken here.)
6. **Post-purchase survey to catch the dark-social + brand demand.** A one-question "How did you hear about us?" on the order-confirmation page consistently reveals that podcasts, TikTok organic, and word-of-mouth drive far more than pixels credit — because those touches convert later as "direct" or branded search. 

**Tooling:** the order ledger as truth; platform pixels + CAPI for optimization (setup and audit → `conversion-tracking-audit`, `server-side-tracking`); platform numbers pulled through the broker (`analytics-connection`) for de-duping; a post-purchase survey if the owner wants one; MMM only once spend justifies it.

**The DTC trap to name for the user:** summing platform-reported conversions. If Meta claims 100 and Google claims 80 but you had 120 orders, you do **not** have 180 conversions — you have 120 with overlapping claims. Anchor on the 120 and allocate the overlap with incrementality, not by trusting whichever platform shouts loudest.

---

## Lead generation and local services

1. **Source of truth = the client's own record of leads** (CRM, form submissions table, call log). Without one, say so: `unknown` until the owner names it.
2. **Keep the stages apart:** form sent, phone tap, WhatsApp tap, lead received, lead qualified, customer won. A tap is intent, not a received lead.
3. **Join on a shared key** (lead id, click id, or the CRM's own source field filled at first touch). Leads that cannot be joined stay `unknown` in the channel table.
4. **Ask how they found the business** (a form field or the person answering the phone); it is reported evidence, not proof.
5. **Judge channels by qualified leads and won customers** where the CRM gives them; with form counts only, say that quality is not measured.
