import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { accountsOn, getAccount, type ListSummary } from "@/lib/accounts";
import { formatDate } from "@/lib/list";

import { deleteAccount, signOut } from "../account-actions";
import { ConfirmButton } from "./confirm-button";
import { SignInForm } from "./sign-in-form";
import { WaitingDraft } from "./waiting-draft";

export const metadata: Metadata = { title: "Saved lists: ShelfRecall" };
export const maxDuration = 120;

function SavedListRow({ list }: { list: ListSummary }) {
  return (
    <li>
      <h2>
        <Link href={`/lists/${list.id}`}>{list.name}</Link>
      </h2>
      <p>
        {list.new > 0 && <strong className="new">{list.new} new. </strong>}
        {list.likely} likely, {list.matched - list.likely} to check
        {list.unclear > 0 && `, ${list.unclear} unclear`}, out of{" "}
        {list.items.toLocaleString("en-US")} {list.items === 1 ? "item" : "items"}
      </p>
      <p className="meta">Last checked {formatDate(list.checked_at)}</p>
    </li>
  );
}

export default async function Page() {
  if (!accountsOn) notFound();
  const account = await getAccount();
  if (!account) {
    return (
      <main>
        <h1>Saved lists</h1>
        <SignInForm />
      </main>
    );
  }
  return (
    <main>
      <h1>Saved lists</h1>
      <WaitingDraft />
      {account.lists.length > 0 ? (
        <ul className="saved">
          {account.lists.map((list) => (
            <SavedListRow key={list.id} list={list} />
          ))}
        </ul>
      ) : (
        <p className="intro">
          Nothing saved yet. <Link href="/">Check a list</Link>, then save it from the results.
        </p>
      )}
      <section className="account">
        <p>Signed in as {account.email}</p>
        <form action={signOut}>
          <button type="submit" className="quiet">
            Sign out
          </button>
        </form>
        <ConfirmButton
          action={deleteAccount}
          question="Delete your account and every saved list? This can’t be undone."
        >
          Delete my account
        </ConfirmButton>
      </section>
    </main>
  );
}
