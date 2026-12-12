import Link from "next/link";
import {money,publicCampaignPath,type Campaign} from "@/lib/campaigns";
import {CampaignProgress} from "@/components/campaign-progress";
import {MageIcon} from "@/components/mage-icon";
export function CampaignCard({campaign:c}:{campaign:Campaign}){
 const progress=Number(c.goal)>0?Math.max(0,Number(c.collected)/Number(c.goal)*100):0;
 const cover=c.gallery?.[0];
 const variant=cover?.variants.find(v=>v.width>=640)||cover?.variants.at(-1);
 return <article className="campaign-card min-w-0 h-full">
 <Link href={publicCampaignPath(c)} className="group flex h-full flex-col rounded-[1.25rem] p-3">
 <div className="relative aspect-[16/11] overflow-hidden rounded-xl bg-secondary">
 {variant?<img src={variant.url} srcSet={cover!.variants.map(v=>v.url+" "+v.width+"w").join(", ")} sizes="(min-width:1024px) 33vw, (min-width:640px) 50vw, 100vw" width={variant.width} height={variant.height} alt={cover?.caption||""} loading="lazy" decoding="async" className="h-full w-full object-cover transition-transform group-hover:scale-[1.03]"/>:c.cover_url?<img src={c.cover_url} alt="" loading="lazy" decoding="async" referrerPolicy="no-referrer" className="h-full w-full object-cover transition-transform group-hover:scale-[1.03]"/>:<div className="grid h-full place-content-center justify-items-center gap-2 bg-[#eaf3dc] text-[#51732a]"><MageIcon name="heart" className="size-10"/><span className="text-xs">Cagnotte solidaire</span></div>}
 </div>
 <div className="flex flex-1 flex-col px-2 pb-2 pt-4">
 <p className="text-xs font-semibold text-[#51732a]">{c.category}</p>
 <h3 className="mt-2 break-words text-xl font-semibold leading-tight tracking-tight group-hover:underline">{c.title}</h3>
 {c.organization&&<p className="mt-2 break-words text-xs text-muted-foreground">{c.organization}</p>}
 <div className="mt-auto pt-5"><CampaignProgress collected={c.collected} goal={c.goal}/>
 <div className="mt-3 flex flex-wrap items-baseline justify-between gap-x-2 gap-y-1 text-sm"><strong className="break-words text-base tabular-nums">{money(c.collected,c.currency)}</strong><span className="text-xs font-medium text-muted-foreground">{Math.round(progress)} %</span></div>
 <p className="mt-1 break-words text-xs text-muted-foreground">Objectif : {money(c.goal,c.currency)}</p>
 <div className="mt-4 flex items-center justify-between gap-2 border-t border-border pt-3"><span className="text-xs text-muted-foreground">{c.contributor_count} participant{c.contributor_count!==1?"s":""}</span><span className="flex items-center gap-1 text-xs font-semibold text-[#173b2c]">Voir <MageIcon name="arrow-right" className="size-4"/></span></div></div>
 </div></Link></article>
}
