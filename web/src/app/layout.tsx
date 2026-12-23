import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "commerce-agent",
  description: "具備 AI 功能的電商平台",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="zh-Hant">
      <body>{children}</body>
    </html>
  );
}
