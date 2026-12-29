import { getSources } from "@/lib/api";
import { emailOwner } from "@/lib/email";
import { shortNames, staleSources } from "@/lib/sources";
import { behindEmail, unreachableEmail } from "@/lib/update-emails";

export const maxDuration = 120;

/** Also in the logs, because nobody sees what a scheduled call answers. */
function answer(text: string, status = 200): Response {
  console.log(`Update check: ${text}`);
  return new Response(text, { status });
}

/**
 * Vercel calls this once a day. The daily job reports its own failures, but it can't
 * report that it never started, so something outside GitHub has to look.
 */
export async function GET(request: Request): Promise<Response> {
  const secret = process.env.CRON_SECRET;
  if (!secret || request.headers.get("authorization") !== `Bearer ${secret}`) {
    return answer("Not allowed", 401);
  }
  let behind: string;
  try {
    const stale = staleSources(await getSources());
    if (stale.length === 0) return answer("Up to date");
    behind = shortNames(stale);
  } catch (error) {
    console.error("Update check failed:", error instanceof Error ? error.name : "");
    await emailOwner(unreachableEmail());
    return answer("Can't reach the data");
  }
  await emailOwner(behindEmail(behind));
  return answer(`Behind: ${behind}`);
}
