import Link from "next/link";
import {Button} from "@/components/ui/button";
import {MageIcon} from "@/components/mage-icon";
import {CampaignCard} from "@/components/campaign-card";
import {getCampaigns} from "@/lib/campaigns";
export const dynamic="force-dynamic";
export default async function Home(){
 const campaigns=await getCampaigns();
 const steps=[{icon:"heart",title:"Créez votre cagnotte",text:"Présentez la cause qui vous tient à cœur."},{icon:"share",title:"Partagez votre cause",text:"Mobilisez vos proches et votre communauté."},{icon:"globe",title:"Ensemble, agissons",text:"Chaque contribution peut faire la différence."}];
 return <main className="shell">
 <section className="hero flex min-h-[420px] flex-col justify-end gap-6 overflow-hidden rounded-[28px] p-7 text-white md:min-h-[500px] md:flex-row md:items-end md:justify-between md:p-12">
 <div><p className="mb-4 text-sm font-medium">La solidarité nous rassemble.</p><h1 className="max-w-3xl text-[clamp(3rem,8vw,7rem)] font-bold leading-[.9] tracking-[-.075em]">Ensemble,<br/>faisons la différence.</h1></div><Button asChild size="lg"><Link href="/campaigns">Découvrir les cagnottes</Link></Button>
 </section>
 <section id="comment" className="section"><h2 className="text-3xl font-bold tracking-tight">La solidarité, en toute simplicité.</h2><p className="mt-2 text-muted-foreground">Trois étapes pour mobiliser autour d'une bonne cause.</p>
 <div className="mt-6 grid gap-4 md:grid-cols-3">{steps.map(s=><article key={s.title} className="rounded-2xl bg-secondary p-7"><MageIcon name={s.icon} className="mb-6 size-7 text-[#597c29]"/><h3 className="font-semibold">{s.title}</h3><p className="mt-2 text-sm text-muted-foreground">{s.text}</p></article>)}</div></section>
 <section className="section"><div className="flex flex-wrap items-center justify-between gap-4"><h2 className="text-3xl font-bold tracking-tight">Des causes à soutenir</h2><Button asChild variant="outline"><Link href="/campaigns">Tout voir</Link></Button></div>
 <div className="mt-6">{campaigns===null?<p role="status" className="text-muted-foreground">Les cagnottes sont momentanément indisponibles.</p>:campaigns.length===0?<p className="text-muted-foreground">Aucune cagnotte publiée pour le moment.</p>:<div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">{campaigns.slice(0,3).map(c=><CampaignCard key={c.slug} campaign={c}/>)}</div>}</div></section>
 <section className="section rounded-3xl bg-secondary p-10 text-center"><p className="text-sm text-muted-foreground">Une communauté qui se mobilise</p><h2 className="mt-4 text-5xl font-bold tracking-tight md:text-7xl">Chaque geste compte.</h2><Button asChild className="mt-7"><Link href="/campaigns">Soutenir une cause</Link></Button></section>
 <section className="section"><h2 className="mb-6 text-3xl font-bold tracking-tight">Questions fréquentes.</h2>{[["Dois-je créer un compte pour contribuer ?","Non. La contribution est prévue sans compte utilisateur."],["Qui peut créer une cagnotte ?","Un particulier ou une organisation représentée par un utilisateur inscrit."],["Où la plateforme sera-t-elle disponible ?","La première version est destinée à la République démocratique du Congo."]].map(([q,a])=><details key={q} className="border-b border-border py-5"><summary className="cursor-pointer font-medium">{q}</summary><p className="mt-3 text-muted-foreground">{a}</p></details>)}</section>
 </main>
}
