/**
 * Opens a server-sent event stream with the session cookie and calls a handler for each named event. A handler gets `close`
 * so it can end the stream on the last event: a browser reconnects by itself when the server closes, which would restart it.
 * `onClosed` runs when the browser gives up for good, for example after a 401 or 404. `onTrouble` runs after each failed
 * reconnect attempt with the number of attempts in a row, which any new event resets. Returns a function that closes the stream.
 */
export function listen(
  url: string,
  handlers: Record<string, (data: unknown, close: () => void) => void>,
  onClosed: () => void,
  onTrouble?: (failures: number) => void,
): () => void {
  const source = new EventSource(url, { withCredentials: true });
  const close = () => source.close();
  let failures = 0;
  for (const [name, handler] of Object.entries(handlers)) {
    source.addEventListener(name, (event) => {
      failures = 0;
      handler(JSON.parse((event as MessageEvent<string>).data), close);
    });
  }
  source.onerror = () => {
    if (source.readyState === EventSource.CLOSED) onClosed();
    else onTrouble?.((failures += 1));
  };
  return close;
}
