import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LEWS - Landslide Early Warning System",
  description: "Integrated InSAR-IoT-ML Landslide Early Warning System Dashboard",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased min-h-screen">
        {children}
      </body>
    </html>
  );
}
