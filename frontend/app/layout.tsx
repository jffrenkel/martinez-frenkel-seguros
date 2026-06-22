import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Martínez Frenkel Seguros Tech",
  description: "Corredora de seguros digital — claro, rápido y con asesoría real.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
