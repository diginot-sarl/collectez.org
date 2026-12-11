import {notFound} from "next/navigation";
import {getCampaign,money} from "@/lib/campaigns";
import {Button} from "@/components/ui/button";
export const dynamic="force-dynamic";
export default async function CampaignPage({params}:{params:Promise<{slug:string}>}){
 const {slug}=await params;const c=await getCampaign(slug);if(!c)notFound();
 const pct=Math.max(0,Math.min(100,Number(c.collected)/Number(c.goal)*100));
 return <main className="shell section"><p className="text-muted-foreground">{c.category}</p><h1 className="mt-2 text-4xl font-bold tracking-tight">{c.title}</h1><div className="mt-8 grid gap-8 lg:grid-cols-[1.7fr_1fr]"><div>{c.cover_url&&<img src={c.cover_url} alt="" className="aspect-video w-full rounded-3xl object-cover"/>}<h2 className="mt-8 text-2xl font-bold">À propos de cette cagnotte</h2><p className="mt-4 whitespace-pre-wrap leading-relaxed">{c.description}</p></div><aside className="h-fit rounded-3xl border border-border p-7"><p className="text-sm text-muted-foreground">Montant collecté</p><p className="mt-2 text-3xl font-bold">{money(c.collected,c.currency)}</p><p className="mt-2 text-sm text-muted-foreground">Objectif : {money(c.goal,c.currency)}</p><div className="my-6 h-2 overflow-hidden rounded-full bg-[#173b2c]"><div className="h-full bg-primary" style={{width:`${pct}%`}}/></div><Button disabled className="w-full">Contribuer</Button><p className="mt-3 text-sm text-muted-foreground">Les paiements seront disponibles après validation de l'intégration.</p></aside></div></main>
}
