// Read-only inspection of the PostHog object on the page. Returns plain data; changes nothing.
// Adapted from PostHog/skills posthog-debugger (MIT): the token is masked, the production-debug
// check is skipped when the run itself added ?__posthog_debug, and internal fields are reported as
// "unknown" when absent, never as a failure.
(() => {
  const mask = (t) => (typeof t === 'string' && t.length > 8) ? t.slice(0, 8) + '... (' + t.length + ' chars)' : 'unknown';
  const addedDebugParam = new URLSearchParams(window.location.search).has('__posthog_debug');
  const out = { installed: false, issues: [], unknown: [] };
  const remote = window._POSTHOG_REMOTE_CONFIG;
  if (typeof posthog === 'undefined') {
    if (remote) {
      out.bundled = true;
      out.tokens = Object.keys(remote).map(mask);
    }
    out.issues.push(remote ? 'PostHog is bundled (not on window)' : 'PostHog not found on the window object');
    return out;
  }
  const ph = posthog;
  const cfg = (k) => ph.config ? ph.config[k] : (ph.get_config ? ph.get_config(k) : undefined);
  out.installed = true;
  out.version = ph.version || ph.LIB_VERSION || 'unknown';
  out.token = mask(cfg('token'));
  out.apiHost = cfg('api_host') || 'unknown';
  out.autocapture = cfg('autocapture');
  out.capturePageview = cfg('capture_pageview');
  out.persistence = cfg('persistence') || 'unknown';
  out.distinctIdKind = (ph.get_distinct_id && ph.get_distinct_id()) ? 'present (value not reported)' : 'unknown';
  out.optedOut = ph.has_opted_out_capturing ? ph.has_opted_out_capturing() : 'unknown';
  // Internal fields: may not exist in current posthog-js. Absent means unknown, not a defect.
  if (!window.__POSTHOG_INSTANCES__) out.unknown.push('__POSTHOG_INSTANCES__ not exposed (multiple-instance check not possible)');
  else if (window.__POSTHOG_INSTANCES__.length > 1) out.issues.push('multiple PostHog instances: may cause duplicate events');
  if (!ph.get_distinct_id || !ph.get_distinct_id()) out.issues.push('PostHog may not be fully initialized');
  if (out.optedOut === true) out.issues.push('this visitor has opted out of capturing (consent state)');
  const debugOn = cfg('debug');
  const local = /^(localhost|127\.0\.0\.1)$/.test(window.location.hostname);
  if (debugOn && !local && !addedDebugParam) out.issues.push('debug mode is enabled in production by the site itself');
  if (debugOn && addedDebugParam) out.unknown.push('debug is on because this run added ?__posthog_debug; not a site finding');
  if (cfg('autocapture') === false) out.issues.push('autocapture is disabled: only manual events are tracked');
  return out;
})()
