type Named = { source: string; last_updated: string };

const AGENCIES: Record<string, { short: string; long: string }> = {
  cpsc: { short: "CPSC", long: "the U.S. Consumer Product Safety Commission (CPSC)" },
  fda: {
    short: "FDA",
    long: "the U.S. Food and Drug Administration (FDA), from the last five years",
  },
  nhtsa: {
    short: "NHTSA",
    long: "the National Highway Traffic Safety Administration (NHTSA), for car seats",
  },
  fsis: { short: "USDA", long: "the U.S. Department of Agriculture (USDA), from the last five years" },
};

export const longName = (source: string) => AGENCIES[source]?.long ?? source.toUpperCase();

/** "CPSC", or "CPSC and USDA". */
export function shortNames(sources: Named[]): string {
  const names = sources.map(({ source }) => AGENCIES[source]?.short ?? source.toUpperCase());
  return new Intl.ListFormat("en-US").format(names);
}

/** The oldest update date is the honest one to show. */
export const oldestUpdate = (sources: Named[]) =>
  sources.map((source) => source.last_updated).sort()[0];
