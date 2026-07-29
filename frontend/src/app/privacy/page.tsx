import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function PrivacyPage() {
  return (
    <div className="container mx-auto max-w-3xl px-4 py-20">
      <h1 className="mb-6 text-4xl font-bold">Privacy Policy</h1>
      <p className="mb-4 text-muted-foreground">
        Your privacy matters. We only collect data needed to provide and improve our services.
      </p>
      <Button asChild variant="outline">
        <Link href="/">Back Home</Link>
      </Button>
    </div>
  );
}
