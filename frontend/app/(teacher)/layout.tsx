import { Gate } from "@/features/auth/Gate";
import { SessionProvider } from "@/features/auth/session";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <SessionProvider><Gate role="teacher">{children}</Gate></SessionProvider>;
}
