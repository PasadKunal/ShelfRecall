const JOB = "https://github.com/PasadKunal/ShelfRecall/actions/workflows/update-recalls.yml";

export const behindEmail = (sources: string) => ({
  subject: "ShelfRecall data is out of date",
  text: `These recalls haven't been updated for more than two days: ${sources}.

New recalls may be missing from the site, and saved lists may not be checked.

Look at the daily job: ${JOB}

If it is turned off, turn it on there. If there are no recent runs, choose Run workflow.
`,
});

export const unreachableEmail = () => ({
  subject: "ShelfRecall can't reach its data",
  text: `The website asked for the recall data and got no answer, so lists can't be checked.

Look at the API on Render first, then at the database on Neon.
`,
});
