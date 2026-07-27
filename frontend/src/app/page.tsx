import Link from "next/link";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="glass fixed inset-x-0 top-0 z-50">
        <div className="container flex h-16 items-center justify-between">
          <Link href="/" className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
              <span className="text-sm font-bold text-primary-foreground">K</span>
            </div>
            <span className="text-lg font-semibold">Kazana</span>
          </Link>
          <nav className="flex items-center gap-6">
            <Link
              href="/about"
              className="text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              About
            </Link>
            <Link
              href="/marketplace"
              className="text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              Marketplace
            </Link>
            <Link
              href="/login"
              className="text-sm text-muted-foreground transition-colors hover:text-foreground"
            >
              Sign In
            </Link>
            <Link
              href="/register"
              className="inline-flex h-9 items-center justify-center rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground shadow transition-colors hover:bg-primary/90"
            >
              Get Started
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-1">
        <section className="container relative flex min-h-[calc(100vh-4rem)] flex-col items-center justify-center pt-16">
          <div className="absolute inset-0 -z-10 bg-[radial-gradient(45%_40%_at_50%_60%,hsl(var(--primary)/0.12),transparent)]" />
          <div className="mx-auto max-w-4xl text-center">
            <div className="mb-6 inline-flex items-center rounded-full border bg-muted/50 px-4 py-1.5 text-sm">
              <span className="mr-2 flex h-2 w-2 rounded-full bg-success" />
              AI-Powered Skills Marketplace
            </div>
            <h1 className="mb-6 text-5xl font-bold leading-tight tracking-tighter md:text-7xl">
              Your Skills.{" "}
              <span className="gradient-text">Verified by AI.</span>
              <br />
              Matched to Work.
            </h1>
            <p className="mx-auto mb-10 max-w-2xl text-lg text-muted-foreground">
              Kazana replaces resumes with verified capability. Build your portfolio
              through real projects, get AI-powered career coaching, and connect with
              employers who value what you can actually do.
            </p>
            <div className="flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
              <Link
                href="/register"
                className="inline-flex h-12 items-center justify-center rounded-xl bg-primary px-8 text-base font-medium text-primary-foreground shadow-lg shadow-primary/25 transition-all hover:shadow-xl hover:shadow-primary/30 hover:scale-105"
              >
                Start Building Your Future
              </Link>
              <Link
                href="/marketplace"
                className="glass inline-flex h-12 items-center justify-center rounded-xl px-8 text-base font-medium transition-all hover:scale-105"
              >
                Explore Projects
              </Link>
            </div>
          </div>

          <div className="mt-20 grid w-full max-w-5xl grid-cols-1 gap-6 md:grid-cols-3">
            {[
              {
                title: "AI Career Coach",
                description:
                  "Your personal AI advisor that analyzes your skills, recommends learning paths, and coaches you through your career journey.",
              },
              {
                title: "Skills Assessment",
                description:
                  "Prove your skills through real challenges, not multiple choice. Get detailed AI feedback and a verified score.",
              },
              {
                title: "Project Marketplace",
                description:
                  "Businesses post real work. AI matches you based on skills, portfolio, and reliability — not keywords.",
              },
            ].map((feature) => (
              <div
                key={feature.title}
                className="glass-card group rounded-2xl p-6 transition-all hover:shadow-md"
              >
                <h3 className="mb-2 text-lg font-semibold">{feature.title}</h3>
                <p className="text-sm text-muted-foreground">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t py-8">
        <div className="container flex flex-col items-center justify-between gap-4 md:flex-row">
          <p className="text-sm text-muted-foreground">
            &copy; {new Date().getFullYear()} Kazana. All rights reserved.
          </p>
          <div className="flex gap-6">
            <Link
              href="/privacy"
              className="text-sm text-muted-foreground hover:text-foreground"
            >
              Privacy
            </Link>
            <Link
              href="/terms"
              className="text-sm text-muted-foreground hover:text-foreground"
            >
              Terms
            </Link>
            <Link
              href="/contact"
              className="text-sm text-muted-foreground hover:text-foreground"
            >
              Contact
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}