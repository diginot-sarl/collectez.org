"use client";
import Link from "next/link";
import {usePathname} from "next/navigation";
import {useEffect,useState} from "react";
import {adminRequest,type AdminSession} from "@/lib/backoffice-client";
import {accountAction,AccountError} from "@/lib/account-client";
import {Button} from "@/components/ui/button";
import {MageIcon} from "@/components/mage-icon";
const links=[{href:"/backoffice",name:"Tableau de bord",icon:"dashboard",section:""},{href:"/backoffice/users",name:"Utilisateurs",icon:"users",section:"users"},{href:"/backoffice/organizations",name:"Organisations",icon:"building",section:"organizations"},{href:"/backoffice/audit",name:"Journal d'audit",icon:"file-2",section:"audit"}];
export function BackofficeShell({children}:{children:React.ReactNode}){
 const path=usePathname(),[session,setSession]=useState<AdminSession|null>(null),[loading,setLoading]=useState(true),[error,setError]=useState(""),[open,setOpen]=useState(false),[busy,setBusy]=useState(false);
 useEffect(()=>{let live=true;adminRequest<AdminSession>("session").then(s=>{if(live)setSession(s)}).catch(e=>{if(live)setError(e instanceof AccountError&&e.status===401?"Connectez-vous pour accéder à l’administration.":"Vous n’avez pas les habilitations nécessaires.")}).finally(()=>{if(live)setLoading(false)});return()=>{live=false}},[]);
 useEffect(()=>{setOpen(false)},[path]);
 if(loading)return <main className="shell section" role="status">Vérification des habilitations…</main>;
 if(!session)return <main className="shell section"><h1 className="text-2xl font-bold">Administration</h1><p role="alert" className="mt-4">{error}</p><div className="mt-5 flex gap-3"><Button asChild><a href="/login">Connexion</a></Button><Button asChild variant="outline"><a href="/">Accueil</a></Button></div></main>;
 const nav=links.filter(l=>!l.section||session.sections.includes(l.section));
 return <div className="min-h-screen bg-secondary"><header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-border bg-card px-4 md:px-6"><div className="flex items-center gap-3"><Button variant="outline" size="icon" className="lg:hidden" aria-label={open?"Fermer le menu":"Ouvrir le menu"} aria-expanded={open} aria-controls="admin-nav" onClick={()=>setOpen(v=>!v)}><MageIcon name={open?"close":"menu"} className="size-5"/></Button><div><p className="text-xs text-muted-foreground">Espace de gestion</p><p className="font-bold">Administration Collectez.org</p></div></div><div className="flex items-center gap-3"><span className="hidden max-w-48 truncate text-sm md:block">{session.name}</span><Button variant="outline" size="sm" disabled={busy} onClick={async()=>{setBusy(true);try{await accountAction("logout");window.location.assign("/login")}catch{setError("Déconnexion impossible.");setBusy(false)}}}>Déconnexion</Button></div></header>
 <div className="lg:grid lg:grid-cols-[240px_minmax(0,1fr)]"><aside className={(open?"block":"hidden")+" border-b border-border bg-[#173B2C] p-4 text-white lg:sticky lg:top-16 lg:block lg:h-[calc(100vh-4rem)] lg:border-0 lg:overflow-y-auto"}><nav id="admin-nav" aria-label="Administration" onKeyDown={e=>{if(e.key==="Escape")setOpen(false)}} className="space-y-1">{nav.map(l=><Link key={l.href} href={l.href} aria-current={path===l.href?"page":undefined} className={"flex items-center gap-3 rounded-xl px-3 py-3 text-sm "+(path===l.href?"bg-[#C5E979] font-semibold text-[#173B2C]":"hover:bg-white/10")}><MageIcon name={l.icon} className="size-5"/>{l.name}</Link>)}<a href="/my-account" className="mt-5 block rounded-xl border border-white/20 px-3 py-3 text-sm">Retour à mon compte</a></nav></aside><main className="min-w-0 p-4 md:p-8">{error&&<p role="alert" className="mb-4">{error}</p>}{children}</main></div></div>
}
