import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function AboutPage() {
  return (
    <div className="container mx-auto max-w-3xl px-4 py-20">
      <h1 className="mb-6 text-4xl font-bold">About Kazana</h1>
      <p className="mb-4 text-lg text-muted-foreground">
        Kazana replaces resumes with verified capability. We use AI to assess real skills through practical challenges, not multiple-choice tests.
      </p>
      <p className="mb-4 text-lg text-muted-foreground">
        Employers get candidates who have proven what they can do. Professionals build a verified portfolio that grows with every project.
      </p>
      <div className="mt-8 flex gap-4">
        <Button asChild variant="outline">
          <Link href="/">Back Home</Link>
        </Button>
        <Button asChild>
          <Link href="/register">Join Kazana</Link>
        </Button>
      </div>
    </div>
  );
}
