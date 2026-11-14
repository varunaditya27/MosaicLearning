import type { ReactNode } from "react";

/** A message about the job with the actions that follow from it. */
export function Notice({ message, alert = true, children }: { message: string; alert?: boolean; children?: ReactNode }) {
  return (
    <div className="well notice" role={alert ? "alert" : undefined}>
      <p>{message}</p>
      {children && <div className="actions">{children}</div>}
    </div>
  );
}
