import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { accountsOn, getList } from "@/lib/accounts";
import { formatDate } from "@/lib/list";

import { deleteList, markSeen } from "../../account-actions";
import { Results } from "../../results";
import { ConfirmButton } from "../confirm-button";
import { EditList } from "./edit-list";

export const metadata: Metadata = { title: "Saved list: ShelfRecall" };
export const maxDuration = 120;

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  if (!accountsOn) notFound();
  const { id } = await params;
  const list = await getList(id);
  if (!list) {
    return (
      <main>
        <h1>List not found</h1>
        <p className="intro">
          It may have been deleted, or you may need to <Link href="/lists">sign in again</Link>.
        </p>
      </main>
    );
  }
  const unseen = list.results.flatMap(({ matches }) =>
    matches.filter((match) => match.new).map((match) => match.id!),
  );
  return (
    <main>
      <h1>{list.name}</h1>
      <p className="intro">
        Checked every day. Last checked {formatDate(list.checked_at)}.{" "}
        <Link href="/lists">All saved lists</Link>
      </p>
      {unseen.length > 0 && (
        <section className="panel">
          <h2>
            {unseen.length} new {unseen.length === 1 ? "match" : "matches"}
          </h2>
          <p>Found since you last looked. They’re at the top of the list.</p>
          <form action={markSeen.bind(null, id, unseen)}>
            <button type="submit">I’ve seen these</button>
          </form>
        </section>
      )}
      <Results response={list} checkedAt={list.checked_at} />
      <section className="account">
        <EditList
          key={list.results.map(({ item }) => item).join("\n") + list.name + list.alerts}
          id={id}
          name={list.name}
          alerts={list.alerts}
          items={list.results.map(({ item }) => item)}
        />
        <ConfirmButton
          action={deleteList.bind(null, id)}
          question="Delete this list? This can’t be undone."
        >
          Delete this list
        </ConfirmButton>
      </section>
    </main>
  );
}
