import Link from "next/link";
import {money,publicCampaignPath,type Campaign} from "@/lib/campaigns";
import {CampaignProgress} from "@/components/campaign-progress";
export function CampaignCard({campaign:c}:{campaign:Campaign}){
 const progress=Number(c.goal)>0?Math.max(0,Number(c.collected)/Number(c.goal)*100):0;
 const cover=c.gallery?.[0];
 const variant=cover?.variants.find(v=>v.width>=640)||cover?.variants.at(-1);
 return <article className="min-w-0">
 <Link href={publicCampaignPath(c)} className="group block">
 <div className="aspect-[16/11] overflow-hidden rounded-2xl bg-secondary">
 {variant?<img src={variant.url} srcSet={cover!.variants.map(v=>v.url+" "+v.width+"w").join(", ")} sizes="(min-width:1024px) 33vw, (min-width:640px) 50vw, 100vw" width={variant.width} height={variant.height} alt={cover?.caption||""} loading="lazy" decoding="async" className="h-full w-full object-cover transition-transform group-hover:scale-105"/>:c.cover_url?<img src={c.cover_url} alt="" loading="lazy" decoding="async" referrerPolicy="no-referrer" className="h-full w-full object-cover transition-transform group-hover:scale-105"/>:<div className="grid h-full place-items-center text-sm text-muted-foreground">Cagnotte solidaire</div>}
 </div>
 <p className="mt-3 text-xs text-muted-foreground">{c.organization||c.category}</p>
 <h3 className="mt-1 text-lg font-semibold leading-tight">{c.title}</h3>
 <div className="mt-4"><CampaignProgress collected={c.collected} goal={c.goal}/></div>
 <div className="mt-2 flex justify-between gap-2 text-sm"><strong>{money(c.collected,c.currency)}</strong><span className="text-muted-foreground">{Math.round(progress)} %</span></div>
 <p className="mt-2 text-xs text-muted-foreground">{c.contributor_count} participant{c.contributor_count!==1?"s":""}</p>
 </Link></article>
}
