"use client";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {useEffect,useState} from "react";
import {Brand} from "@/components/brand";
import {Button} from "@/components/ui/button";
import {MageIcon} from "@/components/mage-icon";
const links=[{href:"/",title:"Accueil"},{href:"/campaigns",title:"Les cagnottes"},{href:"/how-it-works",title:"Comment ça marche"},{href:"/about",title:"À propos"}];
export function SiteHeader(){
 const pathname=usePathname();
 const [open,setOpen]=useState(false);
 useEffect(()=>{setOpen(false)},[pathname]);
 const current=(href:string)=>href==="/"?pathname==="/":pathname===href||pathname.startsWith(href+"/");
 return <header className="sticky top-0 z-40 border-b border-border bg-background/95 backdrop-blur-sm print:hidden"><div className="shell relative py-3 md:py-4">
  <div className="flex items-center justify-between gap-4">
   <Brand/>
   <nav aria-label="Navigation principale" className="hidden items-center gap-6 lg:flex">{links.map(l=><Link key={l.href} href={l.href} aria-current={current(l.href)?"page":undefined} className={"text-sm transition-colors hover:text-foreground "+(current(l.href)?"font-semibold":"text-muted-foreground")}>{l.title}</Link>)}</nav>
   <div className="hidden items-center gap-3 lg:flex"><Button variant="outline" asChild><Link href="/my-account">Mon compte</Link></Button><Button asChild><Link href="/my-account/campaigns/new">Créer une cagnotte</Link></Button></div>
   <Button variant="outline" className="lg:hidden" size="icon" type="button" aria-label={open?"Fermer le menu":"Ouvrir le menu"} aria-expanded={open} aria-controls="mobile-navigation" onClick={()=>setOpen(v=>!v)}><MageIcon name={open?"close":"menu"} className="size-5"/></Button>
  </div>
  <nav id="mobile-navigation" hidden={!open} aria-label="Navigation mobile" onKeyDown={e=>{if(e.key==="Escape")setOpen(false)}} className="mt-4 rounded-2xl border border-border bg-white p-3 lg:hidden">{links.map(l=><Link key={l.href} onClick={()=>setOpen(false)} aria-current={current(l.href)?"page":undefined} href={l.href} className={"block rounded-xl px-4 py-3 text-sm "+(current(l.href)?"bg-secondary font-semibold":"hover:bg-secondary")}>{l.title}</Link>)}<Button asChild variant="outline" className="mt-2 w-full"><Link onClick={()=>setOpen(false)} href="/my-account">Mon compte</Link></Button><Button asChild className="mt-2 w-full"><Link onClick={()=>setOpen(false)} href="/my-account/campaigns/new">Créer une cagnotte</Link></Button></nav>
 </div></header>
}
