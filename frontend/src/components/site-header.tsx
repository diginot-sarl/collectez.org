import Link from "next/link";
import {MageIcon} from "@/components/mage-icon";
export function SiteHeader(){
 return <header className="shell flex flex-wrap items-center justify-between gap-4 py-6">
  <Link href="/" className="flex items-center gap-2 text-xl font-bold tracking-tight"><MageIcon name="heart-fill" className="size-7 text-[#749a36]"/>collectez<span className="-ml-2 text-muted-foreground">.org</span></Link>
  <nav aria-label="Navigation principale" className="flex gap-6 text-sm"><Link href="/">Accueil</Link><Link href="/campaigns">Les cagnottes</Link><Link href="/#comment">Comment ça marche</Link></nav>
 </header>
}
