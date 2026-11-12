/** The job and tab live in the address bar, so a reload resumes the same results. */
export function urlParam(name: string): string | null {
  return typeof window === "undefined" ? null : new URLSearchParams(window.location.search).get(name);
}

export function setUrl(job: string | null, tab: string | null) {
  const params = new URLSearchParams();
  if (job) params.set("job", job);
  if (job && tab) params.set("tab", tab);
  const query = params.toString();
  window.history.replaceState(null, "", query ? `?${query}` : window.location.pathname);
}
