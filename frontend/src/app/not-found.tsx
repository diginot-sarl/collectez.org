import Link from "next/link";
import {Button} from "@/components/ui/button";
export default function NotFound(){return <main className="shell section"><div className="rounded-3xl bg-secondary p-10 text-center md:p-16"><p className="text-6xl font-bold tracking-tight text-[#51732a]">404</p><h1 className="mt-5 text-3xl font-bold">Cette page est introuvable.</h1><p className="mt-3 text-muted-foreground">Le lien est peut-être incorrect ou la cagnotte n'est plus accessible.</p><Button asChild className="mt-7"><Link href="/campaigns">Découvrir les cagnottes</Link></Button></div></main>}
