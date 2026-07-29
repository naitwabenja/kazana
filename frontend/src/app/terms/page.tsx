import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function TermsPage() {
  return (
    <div className="container mx-auto max-w-3xl px-4 py-20">
      <h1 className="mb-6 text-4xl font-bold">Terms of Service</h1>
      <p className="mb-4 text-muted-foreground">
        By using Kazana, you agree to these terms. We are a platform connecting professionals with verified skills to meaningful work.
      </p>
      <Button asChild variant="outline">
        <Link href="/">Back Home</Link>
      </Button>
    </div>
  );
}
