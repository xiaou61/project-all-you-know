import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Code Intelligence",
  description: "GitHub 项目理解与 AI 对话平台"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}

