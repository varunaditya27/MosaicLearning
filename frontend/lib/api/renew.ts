const SIGNED_IN_AREAS = ["/studio", "/lectures", "/teacher", "/student"];

/**
 * A 401 means the session has ended: it was idle too long, reached its limit, or was signed out elsewhere. In a
 * signed-in area the person signs in again and comes back to the same page.
 */
export function signInAgainOn401(response: Response): Response {
  if (response.status !== 401) return response;
  const here = window.location.pathname;
  // A full page load on purpose: it drops every piece of signed-in state the page holds.
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination
  if (SIGNED_IN_AREAS.some((area) => here === area || here.startsWith(`${area}/`))) window.location.href = `/login?next=${encodeURIComponent(here)}`;
  return response;
}
