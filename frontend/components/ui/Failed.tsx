import { Button } from "@/components/ui/Button";
import { Notice } from "@/components/ui/Notice";
import type { ApiError } from "@/lib/api/engine";
import { portalMessage } from "@/lib/copy";

/** A part of the page that did not load, with what went wrong and a way to load it again. */
export function Failed({ error, retry, messages, children }: {
  error: ApiError; retry: () => void; messages?: Partial<Record<string, string>>; children?: React.ReactNode;
}) {
  return <Notice message={portalMessage(error, messages)}><Button small onClick={retry}>Try again</Button>{children}</Notice>;
}
