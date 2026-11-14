const SIGNED_IN_AREAS = ["/studio", "/lectures", "/teacher", "/student"];

/**
 * A response that came back 401 means the short session ran out. Renew it once with the longer-lived refresh cookie and
 * try again. If that fails too, the person signs in again, which also brings them back to where they were.
 */
export async function renewAndRetry(first: Response, retry: () => Promise<Response>): Promise<Response> {
  if (first.status !== 401) return first;
  const renewed = await fetch("/api/v1/auth/refresh", { method: "POST", headers: { "X-Requested-With": "mosaic" } });
  if (renewed.ok) return retry();
  const here = window.location.pathname;
  // A full page load on purpose: it drops every piece of signed-in state the page holds.
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination
  if (SIGNED_IN_AREAS.some((area) => here === area || here.startsWith(`${area}/`))) window.location.href = `/login?next=${encodeURIComponent(here)}`;
  return first;
}
