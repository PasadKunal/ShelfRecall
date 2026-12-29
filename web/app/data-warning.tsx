import type { Source } from "@/lib/api";
import { shortNames, staleSources } from "@/lib/sources";

/** Shown when the daily update has been failing, so nobody trusts old answers. */
export function DataWarning({ sources }: { sources: Source[] }) {
  const stale = staleSources(sources);
  if (stale.length === 0) return null;
  return (
    <p className="problem">
      Our copy of the {shortNames(stale)} recalls is more than two days old, so new recalls may be
      missing.
    </p>
  );
}
