import {Suspense} from "react";
import type { Metadata } from "next";
import "./globals.css";
import { PublicChrome } from "@/components/public-chrome";
import { siteOrigin,indexable } from "@/lib/seo";
import { Analytics } from "@/components/analytics";
export const metadata: Metadata = {metadataBase:new URL(siteOrigin),robots:{index:indexable,follow:indexable},title:{default:"collectez.org — Ensemble, faisons la différence",template:"%s | collectez.org"},description:"La plateforme de cagnottes solidaires en République démocratique du Congo.",openGraph:{siteName:"collectez.org",locale:"fr_CD",type:"website",images:["/brand-social.svg"]}};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="fr"><body><a href="#main-content" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-xl focus:bg-primary focus:p-3 focus:text-primary-foreground">Aller au contenu</a><PublicChrome>{children}</PublicChrome><Suspense fallback={null}><Analytics/></Suspense></body></html>}
