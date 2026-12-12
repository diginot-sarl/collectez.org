import Link from "next/link";
import {Button} from "@/components/ui/button";
import {CampaignCard} from "@/components/campaign-card";
import {getCatalog} from "@/lib/campaigns";
import {FaqList} from "@/components/faq-list";
import {HowItWorksSteps} from "@/components/how-it-works-steps";
export const dynamic="force-dynamic";
export default async function Home(){
 const catalog=await getCatalog();
 const campaigns=catalog?.results;
 return <main className="shell">
 <section className="hero relative flex min-h-[430px] flex-col justify-end gap-6 overflow-hidden rounded-[28px] p-7 text-white md:min-h-[560px] md:p-12">
  <div aria-hidden="true" className="pointer-events-none absolute inset-0 hero-decoration"/>
  <div className="relative z-10"><p className="mb-5 text-sm font-medium text-white/90">La solidarité nous rassemble.</p><div className="flex flex-col items-start justify-between gap-7 lg:flex-row lg:items-end"><h1 className="max-w-4xl text-[clamp(3rem,7.5vw,7rem)] font-bold leading-[.92] tracking-[-.075em]">Ensemble,<br/>faisons la différence.</h1><Button asChild size="lg" className="shrink-0"><Link href="/my-account/campaigns/new">Créer une cagnotte</Link></Button></div></div>
 </section>
 <section id="comment" className="section"><h2 className="text-3xl font-bold tracking-tight md:text-4xl">La solidarité, en toute simplicité.</h2><p className="mt-2 mb-7 text-muted-foreground">Trois étapes pour mobiliser autour d’une bonne cause.</p><HowItWorksSteps/></section>
 <section className="section"><div className="flex flex-wrap items-end justify-between gap-4"><div><h2 className="text-3xl font-bold tracking-tight md:text-4xl">Des causes à soutenir.</h2><p className="mt-2 text-muted-foreground">Découvrez les dernières cagnottes publiées.</p></div><Button asChild variant="outline"><Link href="/campaigns">Toutes les cagnottes</Link></Button></div>
 <div className="mt-7">{!campaigns?<p role="status" className="rounded-2xl bg-secondary p-8 text-muted-foreground">Les cagnottes sont momentanément indisponibles.</p>:campaigns.length===0?<div className="rounded-2xl bg-secondary p-8 text-muted-foreground">Aucune cagnotte publiée pour le moment.</div>:<div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">{campaigns.slice(0,3).map(c=><CampaignCard key={c.slug} campaign={c}/>)}</div>}</div></section>
 <section className="section px-4 py-8 text-center md:py-14"><p className="font-medium">Une communauté qui se mobilise</p>{catalog&&catalog.count>0?<><h2 className="mt-4 text-[clamp(4rem,12vw,9rem)] leading-none tracking-[-.065em] font-bold tabular-nums">{new Intl.NumberFormat("fr-CD").format(catalog.count)}</h2><p className="mt-3 text-lg">Cagnottes publiées sur collectez.org</p></>:<h2 className="mx-auto mt-4 max-w-3xl text-5xl font-bold tracking-tight md:text-7xl">Chaque geste compte.</h2>}<Button asChild size="lg" className="mt-8"><Link href="/campaigns">Soutenir une cause</Link></Button></section>
 <section className="section"><div className="mb-7 flex flex-wrap items-end justify-between gap-4"><h2 className="text-3xl font-bold tracking-tight md:text-4xl">Questions<br/>fréquentes.</h2><Link href="/faq" className="text-sm font-medium underline">Toutes les questions</Link></div><FaqList limit={5}/></section>
 </main>
}
