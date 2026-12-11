import {getCampaigns} from "@/lib/campaigns";
import {CampaignCard} from "@/components/campaign-card";
export const metadata={title:"Les cagnottes"};
export const dynamic="force-dynamic";
export default async function Campaigns(){const data=await getCampaigns();return <main className="shell section"><h1 className="text-4xl font-bold tracking-tight">Les cagnottes</h1><p className="mt-3 text-muted-foreground">Découvrez les causes qui vous tiennent à cœur.</p><div className="mt-10">{data===null?<p role="status">Le service est momentanément indisponible.</p>:data.length===0?<p>Aucune cagnotte publiée.</p>:<div className="grid gap-8 sm:grid-cols-2 lg:grid-cols-3">{data.map(c=><CampaignCard campaign={c} key={c.slug}/>)}</div>}</div></main>}
