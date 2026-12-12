"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {personalRequest} from "@/lib/account-client";
import {Button} from "@/components/ui/button";
import {CampaignStatistics} from "@/components/campaign-reporting";
type Row={id:number;title:string;slug:string;status:string;goal:string;currency:string;can_edit:boolean};
type Page={results:Row[];page:number;pages:number;count:number};
export function OrganizationCampaigns({id,canCreate}:{id:number;canCreate:boolean}){
 const [data,setData]=useState<Page|null>(null),[page,setPage]=useState(1),[error,setError]=useState("");
 useEffect(()=>{let live=true;personalRequest<Page>("organizations/"+id+"/campaigns?page="+page).then(r=>{if(live)setData(r)}).catch(()=>{if(live)setError("Chargement impossible.")});return()=>{live=false}},[id,page]);
 return <><CampaignStatistics id={id} organization/><section className="mt-6 rounded-3xl border border-border p-6"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-bold">Cagnottes</h2>{canCreate&&<Button asChild><Link href={"/my-account/campaigns/new?organization="+id}>Créer une cagnotte</Link></Button>}</div>{error?<p role="alert">{error}</p>:!data?<p role="status">Chargement…</p>:!data.count?<p className="mt-4 text-sm text-muted-foreground">Aucune cagnotte.</p>:<ul className="mt-4 divide-y divide-border">{data.results.map(c=><li key={c.id} className="flex flex-wrap justify-between gap-3 py-3"><div><p className="font-medium">{c.title}</p><p className="text-sm text-muted-foreground">{({draft:"Brouillon",published:"Publiée",closed:"Clôturée",suspended:"Suspendue"} as Record<string,string>)[c.status]} · {c.goal} {c.currency}</p></div>{c.can_edit?<Button asChild variant="outline"><Link href={"/my-account/campaigns/"+c.id}>Gérer</Link></Button>:c.status==="published"?<Link href={"/campaigns/"+c.slug} className="underline">Consulter</Link>:null}</li>)}</ul>}{data&&data.pages>1&&<div className="mt-4 flex justify-between"><Button variant="outline" disabled={data.page<=1} onClick={()=>setPage(data.page-1)}>Précédent</Button><span>{data.page}/{data.pages}</span><Button variant="outline" disabled={data.page>=data.pages} onClick={()=>setPage(data.page+1)}>Suivant</Button></div>}</section></>
}
