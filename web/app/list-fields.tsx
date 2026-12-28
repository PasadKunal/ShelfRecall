/** The fields every saved list has, for saving and for editing. */
export function ListFields({ name = "", alerts = false }: { name?: string; alerts?: boolean }) {
  return (
    <>
      <label htmlFor="name">Name of the list</label>
      <input
        id="name"
        name="name"
        type="text"
        required
        maxLength={80}
        defaultValue={name}
        placeholder="Toddler room"
        autoComplete="off"
      />
      <label className="choice">
        <input type="checkbox" name="alerts" defaultChecked={alerts} />
        <span>
          Email me about new recalls once that’s ready. We don’t send these emails yet, so come
          back to look for new matches.
        </span>
      </label>
    </>
  );
}
