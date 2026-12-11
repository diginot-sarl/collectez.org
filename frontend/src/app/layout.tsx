import type { Metadata } from "next";
import "./globals.css";
import { SiteHeader } from "@/components/site-header";
import { SiteFooter } from "@/components/site-footer";
import { Analytics } from "@/components/analytics";
export const metadata: Metadata = {title:{default:"collectez.org — Ensemble, faisons la différence",template:"%s | collectez.org"},description:"La plateforme de cagnottes solidaires en République démocratique du Congo."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="fr"><body><a href="#main-content" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-xl focus:bg-primary focus:p-3 focus:text-primary-foreground">Aller au contenu</a><SiteHeader/><div id="main-content" tabIndex={-1}>{children}</div><SiteFooter/><Analytics/></body></html>}
