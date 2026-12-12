"use client";
import {analyticsEvent} from "@/lib/analytics-client";
import {useState} from "react";
import {Button} from "@/components/ui/button";
import {MageIcon} from "@/components/mage-icon";
export function CampaignShare({title,path}:{title:string;path:string}){
 const [feedback,setFeedback]=useState("");
 const url=()=>new URL(path,window.location.origin).href;
 async function copy(){analyticsEvent("share_click");try{await navigator.clipboard.writeText(url());setFeedback("Lien copié.")}catch{setFeedback("Copie indisponible. Utilisez l’adresse de la page.")}}
 async function share(){if(!navigator.share){await copy();return}analyticsEvent("share_click");try{await navigator.share({title,url:url()});setFeedback("")}catch(e){if(!(e instanceof DOMException&&e.name==="AbortError"))setFeedback("Partage indisponible. Vous pouvez copier le lien.")}}
 return <div className="grid gap-2"><div className="flex flex-wrap gap-2"><Button variant="outline" onClick={copy} type="button"><MageIcon name="copy" className="size-4"/>Copier</Button><Button variant="outline" onClick={share} type="button"><MageIcon name="share" className="size-4"/>Partager</Button><Button variant="outline" onClick={()=>{analyticsEvent("share_click");window.open("https://wa.me/?text="+encodeURIComponent(title+" "+url()),"_blank","noopener,noreferrer")}} type="button">WhatsApp</Button></div><p role="status" className="text-xs text-muted-foreground">{feedback}</p></div>
}
