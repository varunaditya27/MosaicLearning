const SIGNED_IN_AREAS = ["/studio", "/lectures", "/teacher", "/student"];

/**
 * A 401 means the session has ended: it was idle too long, reached its limit, or was signed out elsewhere. In a
 * signed-in area the person signs in again and comes back to the same address. The call never settles then, so the
 * screen stays as it was while the browser leaves, instead of flashing an error.
 */
export function signInAgainOn401(response: Response): Promise<Response> {
  if (response.status !== 401) return Promise.resolve(response);
  const { pathname, search } = window.location;
  if (!SIGNED_IN_AREAS.some((area) => pathname === area || pathname.startsWith(`${area}/`))) return Promise.resolve(response);
  // A full page load on purpose: it drops every piece of signed-in state the page holds.
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination
  window.location.href = `/login?next=${encodeURIComponent(pathname + search)}&expired=1`;
  return new Promise(() => {});
}
