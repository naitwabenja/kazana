import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function ContactPage() {
  return (
    <div className="container mx-auto max-w-3xl px-4 py-20">
      <h1 className="mb-6 text-4xl font-bold">Contact</h1>
      <p className="mb-4 text-muted-foreground">
        Get in touch with the Kazana team. We are building the future of verified skills and would love to hear from you.
      </p>
      <Button asChild variant="outline">
        <Link href="/">Back Home</Link>
      </Button>
    </div>
  );
}
