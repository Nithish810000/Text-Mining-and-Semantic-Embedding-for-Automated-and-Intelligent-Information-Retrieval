import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TEIR Lab — Text Mining and Semantic Embedding",
  description: "Automated document classification and intelligent information retrieval using text mining, semantic embeddings, hybrid search, reranking, and grounded citations.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
