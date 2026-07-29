import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function MarketplacePage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center p-8 text-center">
      <h1 className="mb-4 text-4xl font-bold">Marketplace</h1>
      <p className="mb-8 max-w-md text-muted-foreground">
        Browse real projects from businesses. AI matches you based on your verified skills and portfolio.
      </p>
      <div className="grid w-full max-w-2xl gap-4 md:grid-cols-2">
        <div className="glass-card rounded-xl p-6 text-left">
          <h3 className="mb-2 font-semibold">Web Development</h3>
          <p className="text-sm text-muted-foreground">Projects coming soon</p>
        </div>
        <div className="glass-card rounded-xl p-6 text-left">
          <h3 className="mb-2 font-semibold">Data Science</h3>
          <p className="text-sm text-muted-foreground">Projects coming soon</p>
        </div>
      </div>
      <div className="mt-8 flex gap-4">
        <Button asChild variant="outline">
          <Link href="/">Back Home</Link>
        </Button>
        <Button asChild>
          <Link href="/register">Get Started</Link>
        </Button>
      </div>
    </div>
  );
}
