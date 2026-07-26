import { redirect } from "next/navigation";

/** The quickstart now lives in the help centre, next to everything that follows it. */
export default function OnboardingPage() {
  redirect("/help/quickstart");
}
