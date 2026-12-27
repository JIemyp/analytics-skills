# Ecommerce: the mechanics every store shares

This fork's adaptation of the upstream ecommerce-platforms reference. The store-platform sections, the platform deprecation calendar and the platform audit steps were removed: each client's own setup is read from the client card and the live site. Only the shared mechanics are kept.

## The mechanics every store shares

The order record is the source of truth. Everything below follows from using it properly.

- **Deduplication is mandatory, not optional.** Nearly every ecommerce setup ends up with two senders for the same purchase (a browser pixel and a server event, or a platform's native channel and an app someone installed). Both fire, both count, revenue doubles. Every pair of senders must share an event ID per purchase (Meta deduplicates on `event_id` + event name; GA4 on `transaction_id`), or one of the senders must be removed. When auditing overcounting, inventory the senders before touching any tag.
- **Value correctness is where trust dies quietly.** Decide once whether reported value includes tax and shipping, apply it identically on every sender, and check the currency. Multi-currency stores can report the shopper's presentment currency to one platform and the store currency to another, which makes ROAS wrong in both directions at once.
- **Item IDs must match the merchant feed.** Dynamic remarketing and Shopping campaigns join purchase item data against the product feed. IDs that do not match (variant ID sent where the feed carries the parent product ID, or vice versa) break the join silently; campaigns keep running on less data and nothing errors.
- **Platforms optimise on the funnel, not just the purchase.** View item, add to cart, and begin checkout feed bidding and retargeting. A purchase-only setup works but underfeeds the algorithms.
- **Refunds are an asymmetry, not a setting.** Google Ads supports conversion adjustments (restate for partial refunds, retract for full ones; gclid and gbraid only, within 54 days of the conversion and within 7 days for bidding to use them, and a retracted conversion can never be adjusted again). GA4 has a standard `refund` event. Meta documents no refund mechanism. Almost nobody wires any of this up, so "are refunds adjusted anywhere?" is a legitimate audit question whose usual answer is no. Consequences in `tracking-discrepancies`.

