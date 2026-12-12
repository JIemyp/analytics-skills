#!/bin/bash
# Validate the GREESPI Analytics skills. Run from anywhere: ./scripts/validate-skills.sh
# Checks (each failing check lists the offending files and lines):
#   1. every SKILL.md has YAML frontmatter with a name (equal to its folder) and a description that says when to use it
#   2. no "mcp__" and no MCP tool instruction ("no MCP" statements are allowed)
#   3. no cloud-CLI commands (gcloud)
#   4. no GA4 edit scope (analytics.edit)
#   5. no store-platform, LinkedIn or WordPress setup content
#   6. no secret-looking strings (private keys, API keys, tokens, database URLs with passwords)
#   7. every Python file parses with the interpreter in $PYTHON (default python3; use /usr/bin/python3 for 3.9)
#   8. every BG-derived skill folder carries the Commons Clause + MIT LICENSE
#   9. none of the company's non-public identifiers appears anywhere in the repo outside .git
#      (GA4 property, PostHog project, Google Ads customer id, Supabase project ref: they come from the broker)
# Exit code 0 when everything passes, 1 otherwise.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILLS="$ROOT/skills"
PY="${PYTHON:-python3}"
FAILS=0
fail() { echo "  FAIL: $1"; FAILS=$((FAILS + 1)); }
section() { echo; echo "== $1"; }

[ -d "$SKILLS" ] || { echo "no skills/ directory at $SKILLS"; exit 1; }
SKILL_FILES=$(find "$SKILLS" -name SKILL.md -type f | sort)
COUNT=$(echo "$SKILL_FILES" | wc -l | tr -d ' ')
echo "GREESPI Analytics skill validation: $COUNT SKILL.md files"

section "1. frontmatter: name + description that says when to use"
while IFS= read -r f; do
  dir=$(basename "$(dirname "$f")")
  fm=$(awk 'NR==1 && $0!="---"{exit} NR==1{next} /^---[[:space:]]*$/{exit} {print}' "$f")
  if [ -z "$fm" ]; then fail "$f: no YAML frontmatter"; continue; fi
  name=$(printf '%s\n' "$fm" | sed -n 's/^name:[[:space:]]*//p' | head -1 | tr -d '"'"'"' \r')
  if [ -z "$name" ]; then fail "$f: frontmatter has no name"; elif [ "$name" != "$dir" ]; then fail "$f: name '$name' differs from folder '$dir'"; fi
  # description may be a one-line value or a folded block (">" / ">-"): take the key line and its indented continuation
  desc=$(printf '%s\n' "$fm" | awk '/^description:/{sub(/^description:[[:space:]]*/,""); print; f=1; next} f && /^[^[:space:]]/{f=0} f{print}' | tr '\n' ' ' | sed 's/^[>|-]*[[:space:]]*//')
  if [ -z "$(echo "$desc" | tr -d ' ')" ]; then fail "$f: frontmatter has no description"
  elif ! echo "$desc" | grep -qiE '\buse (when|before|whenever)\b'; then fail "$f: description does not say when to use it (needs 'Use when', 'Use before' or 'Use whenever')"; fi
done <<< "$SKILL_FILES"

section "2. no MCP tool instructions"
hits=$(grep -rn "mcp__" "$ROOT/skills" "$ROOT/README.md" "$ROOT/HANDOFF.md" 2>/dev/null)
[ -n "$hits" ] && { echo "$hits" | head -20; fail "mcp__ tool names present"; }
hits=$(grep -rnw "MCP" "$SKILLS" 2>/dev/null | grep -viE "no MCP|without MCP|not MCP|has no MCP|have no MCP")
[ -n "$hits" ] && { echo "$hits" | head -20; fail "MCP mentioned as something to use"; }

section "3. no cloud-CLI commands"
hits=$(grep -rniE "gcloud" "$SKILLS" 2>/dev/null); [ -n "$hits" ] && { echo "$hits" | head; fail "gcloud present"; }

section "4. no GA4 edit scope"
hits=$(grep -rniE "analytics\.edit" "$SKILLS" 2>/dev/null); [ -n "$hits" ] && { echo "$hits" | head; fail "analytics.edit present"; }

section "5. no store-platform / LinkedIn / WordPress setup content"
hits=$(grep -rniE "shopify|woocommerce|linkedin|wordpress" "$SKILLS" 2>/dev/null); [ -n "$hits" ] && { echo "$hits" | head -20; fail "store-platform, LinkedIn or WordPress content present"; }

section "6. no secret-looking strings"
PATTERN='-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|ya29\.[0-9A-Za-z_-]{20,}|ph[xc]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|xox[abp]-[0-9A-Za-z-]{10,}|"private_key"[[:space:]]*:[[:space:]]*"|postgres(ql)?://[^[:space:]:@]+:[^[:space:]@]+@|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.|EAA[A-Za-z0-9]{40,}|Bearer [A-Za-z0-9._-]{30,}|ghp_[A-Za-z0-9]{30,}'
hits=$(grep -rnE -e "$PATTERN" "$ROOT/skills" "$ROOT/tests" "$ROOT/README.md" "$ROOT/HANDOFF.md" "$ROOT/scripts" 2>/dev/null | grep -v "validate-skills.sh")
[ -n "$hits" ] && { echo "$hits" | sed "s#^$ROOT/##" | cut -d: -f1,2 | head -20; fail "secret-looking string present (file:line shown, the matching text is not printed)"; }

section "7. Python files parse with $PY ($($PY --version 2>&1))"
while IFS= read -r p; do
  "$PY" -c "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read(), sys.argv[1])" "$p" 2>&1 | tail -1 | grep -q . && fail "$p does not parse with $PY"
done < <(find "$SKILLS" "$ROOT/tests" -name '*.py' -type f | sort)

section "8. Commons Clause LICENSE in every BG-derived folder"
for d in data-analyst statistical-analyst data-storytelling product-analytics ab-test-readout; do
  f="$SKILLS/analytics/$d/LICENSE"
  if [ ! -f "$f" ]; then fail "$d: LICENSE missing"; elif ! grep -q "Commons Clause License Condition v1.0" "$f"; then fail "$d: LICENSE lacks the Commons Clause text"; fi
done

section "9. no non-public identifiers in the repo (they come from the broker)"
# The values are never stored in this public repo. They are read from a local,
# untracked file named by FORBIDDEN_IDS_FILE (one extended-regex alternative per line).
# Without that file the check is skipped and says so.
if [ -n "${FORBIDDEN_IDS_FILE:-}" ] && [ -s "$FORBIDDEN_IDS_FILE" ]; then
  IDS=$(grep -v '^[[:space:]]*$' "$FORBIDDEN_IDS_FILE" | paste -sd'|' -)
  hits=$(grep -rnE -e "$IDS" "$ROOT" --exclude-dir=.git 2>/dev/null | cut -d: -f1,2)
  [ -n "$hits" ] && { echo "$hits" | sed "s#^$ROOT/##" | head -20; fail "non-public identifier present (file:line shown, the value is not printed); use the broker secret instead"; }
else
  echo "skipped: set FORBIDDEN_IDS_FILE to a local file listing the values that must not appear"
fi

echo
if [ "$FAILS" -eq 0 ]; then echo "RESULT: PASS ($COUNT skills, 9 checks)"; exit 0; else echo "RESULT: FAIL ($FAILS problem(s))"; exit 1; fi
