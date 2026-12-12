import Link from "next/link";
import {notFound} from "next/navigation";
import {getOrganization,getCatalog} from "@/lib/campaigns";
import {pageMetadata,noIndex} from "@/lib/seo";
import {CampaignCard} from "@/components/campaign-card";
import {Button} from "@/components/ui/button";
export const dynamic="force-dynamic";
export async function generateMetadata({params}:{params:Promise<{handle:string}>}){const {handle}=await params;try{const org=await getOrganization(handle);return org?pageMetadata(org.name,org.description||"Découvrez les cagnottes de cette organisation.","/o/"+encodeURIComponent(org.handle),org.logo_url||undefined):{title:"Organisation",robots:noIndex}}catch{return {title:"Organisation",robots:noIndex}}}
export default async function Profile({params,searchParams}:{params:Promise<{handle:string}>;searchParams:Promise<{page?:string}>}){
 const {handle}=await params;const org=await getOrganization(handle);if(!org)notFound();
 const query=await searchParams;const requested=typeof query.page==="string"&&/^\d{1,8}$/.test(query.page)?Math.max(1,Number(query.page)):1;
 const data=await getCatalog({organization:handle,page:String(requested)});const pages=data?Math.max(1,Math.ceil(data.count/24)):1;const current=requested>pages?1:requested;
 return <main className="shell section"><section className="rounded-[28px] bg-secondary p-7 md:p-12"><div className="flex flex-wrap items-center gap-5"><div className="grid size-24 place-items-center overflow-hidden rounded-2xl bg-white text-2xl font-bold">{org.logo_url?<img src={org.logo_url} alt="Logo de l’organisation" className="size-full object-contain"/>:org.name.slice(0,2).toUpperCase()}</div><div><p className="text-sm text-muted-foreground">@{org.handle}</p><h1 className="mt-1 text-4xl font-bold tracking-tight">{org.name}</h1></div></div>{org.description&&<p className="mt-6 max-w-3xl whitespace-pre-wrap break-words leading-relaxed">{org.description}</p>}</section><section className="mt-10"><h2 className="text-2xl font-bold">Les cagnottes de cette organisation</h2>{!data?<p className="mt-4">Service temporairement indisponible.</p>:!data.results.length?<p className="mt-4 text-muted-foreground">Aucune cagnotte publiée.</p>:<div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">{data.results.map(c=><CampaignCard key={c.slug} campaign={c}/>)}</div>}{pages>1&&<nav className="mt-7 flex items-center justify-center gap-3" aria-label="Pagination">{current>1&&<Button asChild variant="outline"><Link href={"/o/"+handle+"?page="+(current-1)}>Précédent</Link></Button>}<span>{current}/{pages}</span>{current<pages&&<Button asChild variant="outline"><Link href={"/o/"+handle+"?page="+(current+1)}>Suivant</Link></Button>}</nav>}</section></main>
}
