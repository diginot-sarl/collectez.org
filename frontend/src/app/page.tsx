import Link from "next/link";
import {TrackedAction} from "@/components/tracked-action";
import {Button} from "@/components/ui/button";
import {CampaignCard} from "@/components/campaign-card";
import {getCatalog} from "@/lib/campaigns";
import {MageIcon} from "@/components/mage-icon";
import {FaqList} from "@/components/faq-list";
import {HowItWorksSteps} from "@/components/how-it-works-steps";
export const dynamic="force-dynamic";
export default async function Home(){
 const catalog=await getCatalog();
 const campaigns=catalog?.results;
 return <main className="shell">
 <section className="hero relative flex min-h-[440px] flex-col justify-between gap-12 overflow-hidden rounded-[28px] p-6 text-white sm:p-10 md:min-h-[550px] lg:p-14">
  <div aria-hidden="true" className="pointer-events-none absolute inset-0 hero-decoration"/><div aria-hidden="true" className="hero-orbit"/>
  <div className="relative z-10 flex items-center gap-2 text-xs font-medium uppercase tracking-[.15em] text-[#d7efa8]"><span className="size-2 rounded-full bg-primary"/> La solidarité en RDC</div>
  <div className="relative z-10 max-w-4xl"><h1 className="max-w-4xl text-[clamp(2.9rem,7vw,6.3rem)] font-bold leading-[.98] tracking-[-.065em]">Ensemble,<br/>faisons la<br className="hidden sm:block"/> différence.</h1><p className="mt-6 max-w-lg text-base leading-relaxed text-white/85 md:text-lg">Mobilisez votre entourage, partagez une cause et contribuez aux projets qui comptent pour vous.</p><div className="mt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap"><Button asChild size="lg"><TrackedAction href="/my-account/campaigns/new" event="campaign_create_click">Créer une cagnotte <MageIcon name="arrow-right" className="size-5"/></TrackedAction></Button><Button asChild size="lg" variant="outline" className="border-white/35 bg-transparent text-white hover:bg-white/10"><Link href="/campaigns">Découvrir les cagnottes</Link></Button></div></div>
  <div className="relative z-10 flex flex-wrap gap-x-6 gap-y-2 border-t border-white/15 pt-5 text-sm text-white/75"><span>Particuliers et organisations</span><span>Collectes en USD et CDF</span></div>
 </section>
 <section id="comment" className="section"><h2 className="text-3xl font-bold tracking-tight md:text-4xl">La solidarité, en toute simplicité.</h2><p className="mt-2 mb-7 text-muted-foreground">Trois étapes pour mobiliser autour d’une bonne cause.</p><HowItWorksSteps/></section>
 <section className="section"><div className="flex flex-wrap items-end justify-between gap-4"><div><h2 className="text-3xl font-bold tracking-tight md:text-4xl">Des causes à soutenir.</h2><p className="mt-2 text-muted-foreground">Découvrez les dernières cagnottes publiées.</p></div><Button asChild variant="outline"><Link href="/campaigns">Toutes les cagnottes</Link></Button></div>
 <div className="mt-7">{!campaigns?<p role="status" className="rounded-2xl bg-secondary p-8 text-muted-foreground">Les cagnottes sont momentanément indisponibles.</p>:campaigns.length===0?<div className="rounded-2xl bg-secondary p-8 text-muted-foreground">Aucune cagnotte publiée pour le moment.</div>:<div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">{campaigns.slice(0,3).map(c=><CampaignCard key={c.slug} campaign={c}/>)}</div>}</div></section>
 <section className="section rounded-[28px] bg-[#eaf3dc] px-5 py-12 text-center text-[#173b2c] md:py-20"><p className="font-medium">Une communauté qui se mobilise</p>{catalog&&catalog.count>0?<><h2 className="mt-4 text-[clamp(4rem,12vw,9rem)] leading-none tracking-[-.065em] font-bold tabular-nums">{new Intl.NumberFormat("fr-CD").format(catalog.count)}</h2><p className="mt-3 text-lg">Cagnottes publiées sur collectez.org</p></>:<h2 className="mx-auto mt-4 max-w-3xl text-5xl font-bold tracking-tight md:text-7xl">Chaque geste compte.</h2>}<Button asChild size="lg" className="mt-8 bg-[#173b2c] text-white hover:bg-[#24543e]"><Link href="/campaigns">Soutenir une cause</Link></Button></section>
 <section className="section"><div className="mb-7 flex flex-wrap items-end justify-between gap-4"><h2 className="text-3xl font-bold tracking-tight md:text-4xl">Questions<br/>fréquentes.</h2><Link href="/faq" className="text-sm font-medium underline">Toutes les questions</Link></div><FaqList limit={5}/></section>
 </main>
}
