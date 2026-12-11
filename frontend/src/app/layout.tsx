import type { Metadata } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { Analytics } from "@/components/analytics";
export const metadata: Metadata = {title:{default:"collectez.org — Ensemble, faisons la différence",template:"%s | collectez.org"},description:"La plateforme de cagnottes solidaires en République démocratique du Congo."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="fr"><body><SiteHeader/>{children}<SiteFooter/><Analytics/></body></html>}
