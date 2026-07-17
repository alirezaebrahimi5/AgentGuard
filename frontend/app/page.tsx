import type { Metadata } from "next";
import { LandingPage } from "@/components/landing/landing-page";

export const metadata: Metadata = {
  title: "AgentGuard — Ship AI agents without fear",
  description:
    "Production-grade security for AI agents. Policy engine, run replay, real-time alerts, audit logs, and risk analytics — one Python decorator away.",
};

export default function HomePage() {
  return <LandingPage />;
}
