# Hosting

| Part | Host | Settings it needs |
| --- | --- | --- |
| Database | Neon | none |
| API | Render, from [render.yaml](../render.yaml) | `DATABASE_URL`, `SITE_KEY` |
| Website | Vercel, root folder `web` | `API_URL`, `SITE_KEY`, and for saved lists `GMAIL_USER`, `GMAIL_APP_PASSWORD`, `CRON_SECRET` |
| Daily update | GitHub Actions | secret `DATABASE_URL`, variable `RECALL_UPDATES`, and for alert emails the secrets `GMAIL_USER`, `GMAIL_APP_PASSWORD` |

Keep the database address and site key out of the repo and out of messages.

## First launch

1. Create a Postgres 17 database on Neon. Copy the direct connection string, not
   the pooled one.
2. In the GitHub repo settings, under Secrets and variables, Actions, add the
   secret `DATABASE_URL` and the variable `RECALL_UPDATES` with the value `on`.
3. Run the "Update recalls" workflow by hand. It creates the tables and loads
   every recall.
4. On Render, create a Blueprint from this repo and paste in `DATABASE_URL`.
   Render makes up the `SITE_KEY`.
5. On Vercel, import the repo with `web` as the root folder. Set `API_URL` to the
   Render address and `SITE_KEY` to the value Render made.
6. Check a list on the live site.

## Turn on saved lists

They stay hidden until the website has an address to send sign-in links from.

1. Make a Gmail account only for this. Everyone who signs in sees its address.
2. Turn on 2-Step Verification, then create an app password.
3. Deploy the API, after the "Update recalls" workflow has created the new tables.
4. On Vercel, add `GMAIL_USER` and `GMAIL_APP_PASSWORD`, then redeploy.

## Turn on alert emails

GitHub sends these, right after the daily check. Until the secrets are there, alerts wait
in the database for up to 14 days.

1. Run "Update recalls" once, then deploy the API, so the stop link in the emails works.
2. In the GitHub repo settings, under Secrets and variables, Actions, add the secrets
   `GMAIL_USER` and `GMAIL_APP_PASSWORD`, with the same values as on Vercel.
3. Run the "Test alert email" workflow. The email goes to that mailbox itself.
4. Run "Rehearse an alert" to see a whole alert. It makes up a recall in a throwaway
   database, so the stop link in that email doesn't work.

To stop all alert emails, delete those two secrets.

## Hear about failures

- **The daily job fails:** it emails the `GMAIL_USER` mailbox a link to the failed run. One
  agency failing doesn't stop the others.
- **The job never starts:** the website checks the age of the data once a day, and emails
  the same mailbox when an agency is more than two days behind, or can't be reached at all.
  Vercel runs this, so it works when GitHub doesn't. On Vercel, add `CRON_SECRET` with a
  long random value, then redeploy.
- **Visitors** see a warning when the data is more than two days old.

## Hide saved lists

To hide saved lists again, remove `GMAIL_USER` and redeploy.

## Good to know

- The free API server sleeps after 15 minutes and takes about a minute to wake.
  The website waits for it and says so.
- Each visitor can check 10 lists a minute. Addresses are kept in memory only.
- The API refuses lists that don't come from the website.
- Scheduled jobs on GitHub can start many hours late.
- GitHub pauses scheduled jobs in a public repo after 60 days without activity.
  The site always shows when the data was last updated.
