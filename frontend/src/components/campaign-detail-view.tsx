import Link from "next/link";
import {money,publicCampaignPath,type Campaign} from "@/lib/campaigns";
import {TrackedAction} from "@/components/tracked-action";
import {Button} from "@/components/ui/button";
import {MageIcon} from "@/components/mage-icon";
import {CampaignProgress} from "@/components/campaign-progress";
import {CampaignShare} from "@/components/campaign-share";
import {CampaignGallery} from "@/components/campaign-gallery";
import {CampaignCommunity} from "@/components/campaign-community";
import {CampaignUpdates} from "@/components/campaign-updates";
export function CampaignDetailView({campaign:c}:{campaign:Campaign}){
 const pct=Number(c.goal)>0?Math.max(0,Number(c.collected)/Number(c.goal)*100):0;
 const remaining=Math.max(0,Number(c.goal)-Number(c.collected));
 return <main className="shell section">
 <Link href="/campaigns" className="text-sm font-medium text-muted-foreground hover:underline">← Toutes les cagnottes</Link>
 <div className="mt-5 flex flex-wrap items-center gap-3 text-sm"><span className="rounded-full bg-secondary px-3 py-1 font-medium">{c.category}</span><time className="text-muted-foreground" dateTime={c.published_at}>Publiée le {new Intl.DateTimeFormat("fr-CD",{dateStyle:"long",timeZone:"Africa/Kinshasa"}).format(new Date(c.published_at))}</time></div>
 <h1 className="mt-3 max-w-4xl text-3xl font-bold tracking-[-.04em] md:text-5xl">{c.title}</h1>
 <div className="mt-8 grid min-w-0 gap-6 lg:grid-cols-[minmax(0,1.65fr)_minmax(0,1fr)] lg:gap-8">
 <div className="min-w-0 lg:col-start-1 lg:row-start-1"><CampaignGallery items={c.gallery||[]} legacyCover={c.cover_url}/></div>
 <aside className="min-w-0 h-fit rounded-3xl border border-border bg-card p-5 shadow-[0_10px_40px_#173b2c08] lg:sticky lg:top-24 lg:col-start-2 lg:row-start-1 lg:row-span-2 lg:p-8">
 <p className="text-sm text-muted-foreground">Montant collecté</p><p className="mt-2 break-words text-3xl sm:text-4xl font-bold tracking-tight">{money(c.collected,c.currency)}</p><p className="mt-2 text-sm text-muted-foreground">sur {money(c.goal,c.currency)}</p>
 <div className="mt-6"><CampaignProgress collected={c.collected} goal={c.goal}/></div>
 <div className="mt-3 flex flex-wrap justify-between gap-3 text-sm"><span>{Math.round(pct)} % de l’objectif</span><span className="text-muted-foreground">{c.contributor_count} participant{c.contributor_count!==1?"s":""}</span></div>
 <p className="mt-3 text-sm text-muted-foreground">Restant : {money(String(remaining),c.currency)}</p>
 <Button asChild className="mt-6 w-full" size="lg"><TrackedAction href={"/payment/"+encodeURIComponent(c.slug)} event="contribution_click">Contribuer <MageIcon name="arrow-right" className="size-5"/></TrackedAction></Button><p className="mt-2 text-xs text-muted-foreground">Paiements de test réservés aux cagnottes UAT autorisées. Aucun encaissement réel.</p>
 <div className="mt-6 border-t border-border pt-5"><h2 className="mb-3 text-sm font-semibold">Mobilisez votre entourage</h2><CampaignShare title={c.title} path={publicCampaignPath(c)}/></div>
 <Link href={"/my-account/support?campaign="+encodeURIComponent(c.slug)} className="mt-5 block text-center text-xs text-muted-foreground underline">Signaler cette cagnotte</Link></aside>
 <div className="min-w-0 lg:col-start-1 lg:row-start-2">
 <div className="mt-6 rounded-2xl bg-secondary p-5"><p className="text-xs text-muted-foreground">Organisateur</p><p className="mt-1 font-semibold">{c.organization_handle?<Link href={"/o/"+encodeURIComponent(c.organization_handle)} className="hover:underline">{c.organization}</Link>:c.organization||"Particulier"}</p></div>
 <nav className="mt-8 flex flex-wrap gap-x-5 gap-y-3 border-b border-border pb-3 text-sm" aria-label="Contenu de la cagnotte"><a className="font-semibold underline" href="#description">Description</a><a className="hover:underline" href="#updates">Actualités</a><a className="hover:underline" href="#contributions">Contributions</a><a className="hover:underline" href="#messages">Messages</a></nav>
 <section id="description" className="mt-7 scroll-mt-8"><h2 className="text-2xl font-bold">À propos de cette cagnotte</h2><p className="mt-4 whitespace-pre-wrap break-words leading-relaxed">{c.description}</p></section><CampaignUpdates slug={c.slug}/><CampaignCommunity slug={c.slug}/></div>
</div></main>
}
