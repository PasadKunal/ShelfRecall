import "server-only";

import { createTransport } from "nodemailer";

import { signInEmail } from "@/lib/sign-in-email";

// Fixed, not taken from the request. Otherwise someone could have us email a link
// that leads to their own site.
const SITE = process.env.VERCEL ? "https://shelfrecall.vercel.app" : "http://localhost:3000";

export async function sendSignInLink(email: string, token: string): Promise<void> {
  const message = signInEmail(SITE, token);
  const user = process.env.GMAIL_USER;
  if (!user) {
    if (process.env.NODE_ENV !== "development") throw new Error("GMAIL_USER is not set");
    console.log(message.text);
    return;
  }
  const transport = createTransport({
    host: "smtp.gmail.com",
    port: 465,
    secure: true,
    // Google shows app passwords with spaces in them.
    auth: { user, pass: process.env.GMAIL_APP_PASSWORD?.replace(/\s/g, "") },
    connectionTimeout: 15_000,
    socketTimeout: 15_000,
  });
  await transport.sendMail({
    from: { name: "ShelfRecall", address: user },
    to: { name: "", address: email },
    ...message,
  });
}
