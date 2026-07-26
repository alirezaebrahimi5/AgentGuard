import { PlatformAuthProvider } from "@/lib/platform-auth";

/**
 * Wraps every /platform route, login included — the login page needs the same context to
 * store the token it receives. The guard lives one level down, in the console group, so
 * that signing in is reachable while signed out.
 */
export default function PlatformRootLayout({ children }: { children: React.ReactNode }) {
  return <PlatformAuthProvider>{children}</PlatformAuthProvider>;
}
