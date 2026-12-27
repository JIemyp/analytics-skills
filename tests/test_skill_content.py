"""The skill texts keep what the decision report requires: the section-4 examples, the fixes, the stack facts, the rules."""
import os
import re
import unittest

from helpers import REPO, SKILLS, read, skill

EXPECTED = """analytics-principles attribution tracking-discrepancies data-storytelling statistical-analyst ga4-data-api
ga4-gtm-implementation conversion-tracking-audit server-side-tracking ga4-admin-read posthog-debugger
data-analyst ab-test-readout ab-testing product-analytics posthog-experiment-audit first-party-attribution
analytics-connection analytics-write analytics-team-checklist""".split()


def flat(text):
    return re.sub(r"\s+", " ", text.replace("**", "").replace("`", ""))


def has(skill_name, rel, snippet):
    return flat(snippet) in flat(read(skill(skill_name, *rel.split("/"))))


class Layout(unittest.TestCase):
    def test_exactly_the_twenty_named_skills(self):
        found = sorted(d for d in os.listdir(SKILLS) if os.path.isfile(os.path.join(SKILLS, d, "SKILL.md")))
        self.assertEqual(found, sorted(EXPECTED))

    def test_bg_derived_folders_carry_the_license_and_it_is_the_same_text(self):
        texts = set()
        for name in ("data-analyst", "statistical-analyst", "data-storytelling", "product-analytics", "ab-test-readout"):
            text = read(skill(name, "LICENSE"))
            self.assertIn("Commons Clause License Condition v1.0", text)
            self.assertIn("MIT License", text)
            texts.add(text)
        self.assertEqual(len(texts), 1)

    def test_notices_hold_full_license_texts_and_every_modification(self):
        text = read(os.path.join(REPO, "THIRD_PARTY_NOTICES.md"))
        self.assertEqual(text.count("Permission is hereby granted, free of charge"), 5)   # four MIT files + the BG MIT part
        self.assertIn("Apache License", text)
        self.assertIn("END OF TERMS AND CONDITIONS", text)
        self.assertIn("Commons Clause License Condition v1.0", text)
        mods = text[text.index("## Modifications"):text.index("## License texts")]
        for needle in ("query_optimizer.py", "finding_checker.py", "run_test.py", "test_impl.py", "hypothesis_tester.py",
                       "google_api.py", "posthog_api.py", "pg_read_export.py", "ph_page_check.py", "ph_inspect.js"):
            self.assertIn(needle, mods, needle)


class ReportExamples(unittest.TestCase):
    """Report section 4: each example must survive in the adapted text."""

    def test_senior_analytics_examples(self):
        self.assertTrue(has("analytics-principles", "SKILL.md", "A rate or efficiency metric divides a numerator and denominator that cover the same closed observation window. Never divide a full period's spend by a partial period's conversions or revenue"))
        self.assertTrue(has("analytics-principles", "SKILL.md", "The symptom a defect would explain (a dip, a gap between two tools, a count that looks wrong) is a hypothesis until the data shows the mechanism. Write \"consistent with\" or \"would explain,\""))
        self.assertTrue(has("attribution", "SKILL.md", "Never sum across platforms."))
        self.assertTrue(has("attribution", "SKILL.md", "Example: Meta 7-day and Google 30-day conversions are incompatible; refuse to add them and report them side by side until reconciled."))
        self.assertTrue(has("tracking-discrepancies", "SKILL.md", "10-30% Ads-vs-GA4 gap is normal. Investigate when: gap >40%, direction flips, gap changes suddenly, or one platform reads zero."))
        self.assertTrue(has("data-storytelling", "SKILL.md", "\"Conversion rose 0.9%\" when it went from 2.9% to 3.8%. The relative change is 31%; the change is 0.9 percentage points."))

    def test_tracking_specialist_examples(self):
        self.assertTrue(has("conversion-tracking-audit", "SKILL.md", "A tag firing is not a conversion arriving"))
        self.assertTrue(has("conversion-tracking-audit", "SKILL.md", "Preview mode proves the tag executed. Only the destination platform proves the conversion was received."))
        self.assertTrue(has("conversion-tracking-audit", "SKILL.md", "`__awct` absent means **no conversion tag is live**. It does not mean no tag exists"))
        self.assertTrue(has("conversion-tracking-audit", "SKILL.md", "On Google requests read the `gcs` consent parameter; `gcs=G100` means the conversion is discarded or modeled despite everything being installed."))
        self.assertTrue(has("conversion-tracking-audit", "SKILL.md", "confirm only 1 Primary conversion action exists for this real-world action. If a GA4 key event import for the same purchase also sits at Primary, demote one to Secondary"))
        self.assertTrue(has("server-side-tracking", "SKILL.md", "Each real-world conversion sent from both must share the same event_id and event_name, because Meta deduplicates on that pair only"))
        self.assertTrue(has("server-side-tracking", "SKILL.md", "\"lead\" versus \"Lead\" are different names"))
        self.assertTrue(has("server-side-tracking", "SKILL.md", "Trace one real test event from user action to browser request, server request, platform receipt, deduplication, report, and CRM record."))
        self.assertTrue(has("ga4-gtm-implementation", "references/ga4-implementation.md", "Clear ecommerce before sending (best practice) dataLayer.push({ ecommerce: null });"))

    def test_data_and_product_analyst_examples(self):
        self.assertTrue(has("statistical-analyst", "SKILL.md", "A test on 50,000 sessions from 4,000 users treats every session as an independent observation"))
        self.assertTrue(has("statistical-analyst", "SKILL.md", "Aggregate to the unit of assignment before testing"))
        self.assertTrue(has("ab-test-readout", "SKILL.md", "The readout checks the experiment before the result: sample-ratio mismatch (chi-square against the planned split, alarm at p < 0.001), users in more than one arm, users with several rows. Any of those makes the verdict FIX and marks the result *UNRELIABLE*."))
        self.assertTrue(has("ab-testing", "SKILL.md", "It is not the probability that the result is random, that the null is true, or that a variant will win again."))
        self.assertTrue(has("analytics-principles", "SKILL.md", "Cohort rates use only cohorts whose observation window has ended"))
        self.assertTrue(has("analytics-principles", "SKILL.md", "exclude it from the denominator and label it as pending"))
        self.assertTrue(has("data-analyst", "SKILL.md", "Run data_profiler.py on every new export. Exit 1 means something changes the numbers (duplicate keys, unparseable dates or amounts, placeholder nulls, label variants)"))
        self.assertTrue(has("posthog-experiment-audit", "SKILL.md", "URL targeting via person property ($current_url = ...): uses the *latest URL the person has been seen on*, not the current page. Stale by definition."))
        self.assertTrue(has("posthog-experiment-audit", "SKILL.md", "Exact-match on a path fragment"))
        self.assertTrue(has("first-party-attribution", "SKILL.md", "when identity is ambiguous, send nothing. A missing journey is a data gap; a wrong merge is corruption."))


class Fixes(unittest.TestCase):
    def test_outdated_ga4_gtm_items_are_fixed(self):
        both = flat(read(skill("ga4-gtm-implementation", "references", "ga4-implementation.md")) + read(skill("ga4-gtm-implementation", "references", "gtm-implementation.md")))
        self.assertIn("Mark as key event", both)
        self.assertNotIn("Mark as conversion", both)
        self.assertNotIn("Tag Type: Google Analytics: GA4 Configuration", both)
        self.assertIn("Tag Type: Google tag", both)
        self.assertIn("'ad_user_data': 'denied'", both.replace('"', "'"))
        self.assertIn("'ad_personalization': 'denied'", both.replace('"', "'"))
        self.assertIn("retired by Google in 2023", both)
        self.assertIn("a GA4 360 property can keep longer", both)
        self.assertFalse(os.path.exists(skill("ga4-gtm-implementation", "references", "event-library.md")))
        for custom in ("product_viewed", "product_added_to_cart", "purchase_completed"):
            self.assertNotIn("`%s`" % custom, read(skill("ga4-gtm-implementation", "SKILL.md")).replace("(`product_viewed`, `product_added_to_cart`, `purchase_completed`)", ""))

    def test_ecommerce_dedup_key_is_created_once(self):
        gtm = flat(read(skill("ga4-gtm-implementation", "references", "gtm-implementation.md")))
        self.assertIn("eventID: '{{DL - ecommerce.event_id}}'", gtm.replace('"', "'"))
        self.assertIn("A tag that invents its own random id", gtm)

    def test_srm_rule_is_chi_square_not_five_percent(self):
        audit = read(skill("posthog-experiment-audit", "SKILL.md"))
        self.assertIn("chi-square against the planned split, alarm at p < 0.001", audit)
        self.assertIn("0.00015", audit)
        self.assertNotIn("imbalance exceeds ~5% with non-trivial volume", audit.replace("\"imbalance exceeds ~5% with non-trivial volume\"", ""))
        self.assertIn("SRM", read(skill("ab-testing", "SKILL.md")))

    def test_debugger_fixes(self):
        text = read(skill("posthog-debugger", "SKILL.md"))
        for needle in ("Mask it", "first-party proxy host", "Plain statuses", "headless Playwright", "optional", "skips that finding when this run added the parameter itself"):
            self.assertIn(needle, text)
        self.assertNotIn("mcp__", text)


class DepartmentSkills(unittest.TestCase):
    def test_connection_has_the_stack_facts_and_secret_names(self):
        text = read(skill("analytics-connection", "SKILL.md"))
        for needle in ("client card", "GTM container", "not_applicable", "BLOCKED", "unknown", "GA4_PROPERTY_ID", "first-party proxy",
                       'export GA4_PROPERTY_ID="<from the client card>"; handoff-with',
                       "GOOGLE_SERVICE_ACCOUNT_JSON", "SUPABASE_DATABASE_URL", "AGENCY_ADS_SERVICE_ACCOUNT_JSON",
                       "AGENCY_ADS_DEVELOPER_TOKEN", "GOOGLE_ADS_CUSTOMER_ID", "POSTHOG_PERSONAL_API_KEY", "POSTHOG_PROJECT_ID", "POSTHOG_HOST",
                       "--env", "--key-env", "generate_lead", "handoff-with", "set default_transaction_read_only = on", "no MCP servers"):
            self.assertIn(needle, text, needle)

    def test_examples_export_every_account_id_they_name(self):
        """An id comes from the client card: a bash block that names one in handoff-with must export it first."""
        ids = ("GA4_PROPERTY_ID", "POSTHOG_PROJECT_ID", "POSTHOG_HOST", "GOOGLE_ADS_CUSTOMER_ID")
        seen = 0
        for root, _, files in os.walk(SKILLS):
            for name in files:
                if not name.endswith(".md"):
                    continue
                for block in re.findall(r"```bash\n(.*?)```", read(os.path.join(root, name)), re.S):
                    exported = ""
                    for row in block.split("\n"):
                        exported += " ".join(re.findall(r"^export .*?(?=;|$)", row))
                        for call in re.findall(r"handoff-with ([A-Z0-9_,]+)", row):
                            for needed in set(call.split(",")) & set(ids):
                                seen += 1
                                self.assertIn(needed + "=", exported, "%s: %s" % (name, row))
        self.assertGreater(seen, 10)

    def test_lead_generation_is_covered(self):
        for skill_name in ("ga4-gtm-implementation", "conversion-tracking-audit", "product-analytics", "server-side-tracking"):
            self.assertTrue(has(skill_name, "SKILL.md", "generate_lead"), skill_name)

    def test_checklist_ends_with_the_client_match_line(self):
        self.assertTrue(has("analytics-team-checklist", "SKILL.md", "28. The client and the property (or account) match the client card and the name returned by the API"))

    def test_write_skill_rules(self):
        text = read(skill("analytics-write", "SKILL.md"))
        for needle in ("BEFORE", "AFTER", "UNDO", "recorded", "workspace", "published only after", "Google Ads department", "GTM, GA4, Google Ads, Meta, TikTok or PostHog"):
            self.assertIn(needle, text, needle)
        self.assertRegex(flat(text), r"Execute only after the human decision is recorded")

    def test_checklist_has_the_required_guardrails(self):
        text = flat(read(skill("analytics-team-checklist", "SKILL.md")))
        for needle in ("Matching windows", "Observed vs hypothesis", "pass, fail, unknown, not_applicable", "No summing across platforms",
                       "Profiler before analysis", "SRM before verdict", "date range", "time zone", "No PII"):
            self.assertIn(needle, text, needle)

    def test_no_script_or_skill_pins_a_secret_value_or_personal_data(self):
        for root, _, files in os.walk(SKILLS):
            for name in files:
                if name.endswith((".md", ".py", ".js", ".json")):
                    text = read(os.path.join(root, name))
                    self.assertNotRegex(text, r"[A-Za-z0-9._%+-]+@(gmail|yahoo|hotmail)\.com", os.path.join(root, name))


if __name__ == "__main__":
    unittest.main()
