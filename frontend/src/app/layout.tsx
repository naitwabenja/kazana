import type { Metadata } from "next";
import { Inter, Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import { ThemeProvider } from "@/components/shared/theme-provider";
import { QueryProvider } from "@/components/shared/query-provider";
import { Toaster } from "@/components/ui/sonner";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
});

const displayFont = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-display",
  weight: ["400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: "Kazana - AI-Powered Skills Marketplace",
  description:
    "Kazana helps you build verified skills, complete real projects, and connect with employers. Your career operating system powered by AI.",
  keywords: [
    "skills marketplace",
    "AI career coach",
    "verified skills",
    "portfolio building",
    "freelance Kenya",
    "career development",
    "skill assessment",
  ],
  openGraph: {
    title: "Kazana - AI-Powered Skills Marketplace",
    description:
      "Your career operating system. Build verified skills, complete real projects, and connect with employers.",
    type: "website",
    locale: "en_KE",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.variable} ${displayFont.variable} font-sans`}>
        <ThemeProvider
          attribute="class"
          defaultTheme="system"
          enableSystem
          disableTransitionOnChange
        >
          <QueryProvider>
            {children}
            <Toaster richColors position="top-right" />
          </QueryProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
