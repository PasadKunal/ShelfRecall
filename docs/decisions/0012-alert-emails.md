# 12. Send alert emails from the daily job

Date: 2026-12-29

## Decision

After the daily check, the same GitHub job emails each person their new matches. There is
no separate Alert Service, as the plan had. One job once a day doesn't need one, and
Render's free plan blocks email.

## How it works

- One email per person per day, with all their lists in it. "Likely match" comes first.
- Alerts are marked as sent in the same transaction that sends the email. If Gmail refuses
  it, they stay waiting. If the database connection breaks right after sending, the email
  goes out twice. We prefer that to an alert nobody gets.
- A match the person has already seen isn't emailed, and neither is one from a list with
  emails turned off.
- Alerts that can't be delivered are dropped after 14 days. They are still shown as new on
  the site.
- At most 90 people are emailed a day. Gmail allows about 500 emails, and sign-in links can
  use 400. Anyone left over comes first the next day.
- The subject never names an item, because phones show it on a locked screen.

## Stopping them

Every email has a link that turns emails off for all of a person's lists, without signing
in. It takes a click, because some mail programs open every link. The secret in the link is
stored as it is, not as a hash, because each email has to include it. All it can do is turn
emails off.

## Limits

- Gmail can put these emails in spam.
- Gmail keeps a copy of each sent email, so deleting an account doesn't remove those. The
  privacy page says so.
- The job's log is public, so it prints totals and error types only.
