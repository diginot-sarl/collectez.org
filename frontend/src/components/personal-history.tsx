"use client";
import Link from "next/link";
import {useEffect,useState} from "react";
import {Button} from "@/components/ui/button";
import {personalRequest} from "@/lib/account-client";
type Campaign={id:number;title:string;slug:string;status:string;goal:string;currency:string;created_at:string};
type Contribution={reference:string;contribution_code:string;campaign_title:string;campaign_slug:string;campaign_public:boolean;amount:string;currency:string;status:string;created_at:string};
type Page={results:(Campaign|Contribution)[];page:number;pages:number;count:number};
const labels:Record<string,string>={draft:"Brouillon",published:"Publiée",closed:"Clôturée",suspended:"Suspendue",pending:"En attente",confirmed:"Confirmé",failed:"Échoué",refunded:"Remboursé"};
function amount(value:string,currency:string){return new Intl.NumberFormat("fr-CD",{style:"currency",currency}).format(Number(value))}
function History({kind}:{kind:"campaigns"|"contributions"}){
 const [page,setPage]=useState(1);
 const [data,setData]=useState<Page|null>(null);
 const [error,setError]=useState("");
 const [retry,setRetry]=useState(0);
 useEffect(()=>{let active=true;setData(null);setError("");personalRequest<Page>(kind+"?page="+page).then(v=>{if(active)setData(v)}).catch(()=>{if(active)setError("Impossible de charger les données.")});return()=>{active=false}},[kind,page,retry]);
 const heading=kind==="campaigns"?"Mes cagnottes":"Mes contributions";
 return <section className="rounded-3xl border border-border bg-card p-6 md:p-7"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-bold">{heading}</h2>{kind==="campaigns"&&<Button asChild><Link href="/my-account/campaigns/new">Créer</Link></Button>}</div>
 {error?<div className="mt-4"><p role="alert" className="text-sm">{error}</p><Button variant="outline" className="mt-2" onClick={()=>setRetry(v=>v+1)}>Réessayer</Button></div>:!data?<p className="mt-4 text-sm text-muted-foreground" role="status">Chargement…</p>:data.count===0?<div className="mt-4 rounded-xl bg-secondary p-4 text-sm text-muted-foreground">{kind==="campaigns"?"Vous n’avez pas encore de cagnotte personnelle.":"Aucune contribution associée à ce compte."}</div>:<ul className="mt-4 divide-y divide-border">{data.results.map(row=>{
 const campaign="id" in row;const title=campaign?row.title:row.campaign_title;const slug=campaign?row.slug:row.campaign_slug;const visible=campaign?row.status==="published":row.campaign_public;
 return <li key={campaign?row.id:row.reference} className="flex flex-wrap items-center justify-between gap-3 py-4"><div className="min-w-0"><p className="break-words font-medium">{visible?<Link href={"/campaigns/"+encodeURIComponent(slug)} className="hover:underline">{title}</Link>:title}</p><p className="mt-1 text-xs text-muted-foreground">{new Date(row.created_at).toLocaleDateString("fr-CD",{timeZone:"Africa/Kinshasa"})} · {labels[row.status]||row.status}</p>{!campaign&&<p className="mt-1 break-words font-mono text-xs text-muted-foreground">{row.contribution_code}</p>}</div><p className="text-sm font-semibold">{amount(campaign?row.goal:row.amount,row.currency)}</p>{campaign&&<Button asChild variant="outline"><Link href={"/my-account/campaigns/"+row.id}>Gérer</Link></Button>}{!campaign&&<Button asChild variant="outline"><Link href={"/my-account/contributions/"+row.reference}>Détails</Link></Button>}</li>
 })}</ul>}
 {data&&data.pages>1&&<nav aria-label={"Pagination "+heading} className="mt-4 flex items-center justify-between gap-2"><Button variant="outline" disabled={data.page<=1} onClick={()=>setPage(data.page-1)}>Précédent</Button><span className="text-xs">{data.page}/{data.pages}</span><Button variant="outline" disabled={data.page>=data.pages} onClick={()=>setPage(data.page+1)}>Suivant</Button></nav>}
 </section>
}
export function PersonalHistory(){return <div className="mt-6 grid gap-6 lg:grid-cols-2"><History kind="campaigns"/><History kind="contributions"/></div>}
