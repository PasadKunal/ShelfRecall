# 8. Saved lists and sign-in by email

Date: 2026-12-28

## Decision

A person can save up to three lists of 1,000 items. They sign in with a link sent by
email. Every saved item is checked again after each recall update. New matches are marked
on the site, and queued for the Alert Service if the owner asked for emails.

## Signing in

- There are no passwords to store or leak.
- A link works once, for 15 minutes. A sign-in lasts 30 days. The database holds only
  hashes of both, so a copy of it can't be used to sign in.
- The secret in the link comes after a `#`, which browsers never send to a server, so it
  can't end up in a log.
- Opening the link isn't enough. The person has to press a button, because some mail
  programs open every link to scan it and would use it up.
- The account is only created once a link is used, so nobody can sign up someone else.
- One address can get 5 links an hour, and the site can send 400 a day. Gmail allows
  about 500.
- The API makes the links and the website emails them. Render's free plan blocks email.
- Without `SITE_KEY` the API refuses all of this, because anyone could sign in as anyone.

## New matches

- Each item and recall pair is stored once and never forgotten. A match that disappears
  and comes back isn't news the second time.
- Matches found while saving or editing count as seen, because the person is looking at
  them.
- All matches are stored, not only the best five. Otherwise a new recall that ranked
  sixth would go unnoticed.
- "Seen" takes a click and covers only the matches that were on the page.
- An edited notice or a better matcher can produce a new match with an old recall. That
  is reported too, since the owner hasn't heard about it.

## The outbox

A match and its waiting alert are saved in one database transaction. If the job crashes,
both are there or neither is, and the next run finds what is missing. An alert has an
event ID, so the Alert Service can ignore one it already has.

The alert holds no email address. Before sending, the Alert Service has to look up the
owner, and skip the alert if the match has been seen or emails were turned off.

## Limits

- Emails about new matches came a day later, see [decision 12](0012-alert-emails.md).
- The daily job checks every item against every recall. That is fine for a few dozen long
  lists. Beyond that it should only look at recalls that changed.
- The job's log is public, so it prints totals and error types only.
