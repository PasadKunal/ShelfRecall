/** The secret goes after a #, which browsers never send to a server or its logs. */
export function signInEmail(site: string, token: string) {
  const link = `${site}/sign-in#${token}`;
  return {
    subject: "Your ShelfRecall sign-in link",
    text: `Open this link to sign in to ShelfRecall:

${link}

It works once, for 15 minutes. Open it in the browser where you made your list.

If you didn't ask for this, you can ignore it. Nobody can sign in without the link.
`,
  };
}
