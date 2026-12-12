"use client";
import {useEffect,useState} from "react";
import {Button} from "@/components/ui/button";
import {manageRequest} from "@/lib/campaign-manage-client";
type Row={id:number;name:string;text:string;approved:boolean;created_at:string};
type Page={results:Row[];page:number;pages:number;count:number};
export function SupportModeration({id}:{id:number}){
 const [data,setData]=useState<Page|null>(null),[page,setPage]=useState(1),[rev,setRev]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState("");
 useEffect(()=>{let live=true;manageRequest<Page>("/"+id+"/messages?page="+page).then(d=>{if(live)setData(d)}).catch(()=>{if(live)setError("Messages indisponibles.")});return()=>{live=false}},[id,page,rev]);
 async function moderate(m:Row){if(busy)return;setBusy(true);setError("");try{await manageRequest("/"+id+"/messages/"+m.id,"POST",{approved:!m.approved});setRev(v=>v+1)}catch(e){setError(e instanceof Error?e.message:"Action impossible.")}finally{setBusy(false)}}
 return <section className="mt-6 rounded-3xl border border-border p-6"><h2 className="text-xl font-bold">Modération des messages</h2>{!data?<p role="status" className="mt-3 text-sm">Chargement…</p>:!data.count?<p className="mt-3 text-sm text-muted-foreground">Aucun message de soutien.</p>:<ul className="mt-4 divide-y divide-border">{data.results.map(m=><li key={m.id} className="py-4"><div className="flex flex-wrap items-center justify-between gap-2"><p className="font-medium">{m.name} · {m.approved?"Publié":"Non publié"}</p><Button variant="outline" disabled={busy} onClick={()=>void moderate(m)}>{m.approved?"Masquer":"Approuver"}</Button></div><p className="mt-3 whitespace-pre-wrap break-words text-sm">{m.text}</p></li>)}</ul>}{data&&data.pages>1&&<div className="mt-4 flex justify-between"><Button variant="outline" disabled={data.page<=1} onClick={()=>setPage(data.page-1)}>Précédent</Button><span>{data.page}/{data.pages}</span><Button variant="outline" disabled={data.page>=data.pages} onClick={()=>setPage(data.page+1)}>Suivant</Button></div>}{error&&<p role="alert" className="mt-3">{error}</p>}</section>
}
