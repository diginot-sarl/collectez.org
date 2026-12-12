"use client";
import {useEffect,useRef,useState} from "react";
import type {CampaignMedia} from "@/lib/campaigns";
import {MageIcon} from "@/components/mage-icon";
import {Button} from "@/components/ui/button";

function Photo({item,sizes,small=false,priority=false,contain=false}:{item:CampaignMedia;sizes:string;small?:boolean;priority?:boolean;contain?:boolean}){
 const variants=item.variants;
 const image=variants[small?0:variants.length-1];
 if(!image)return null;
 return <img src={image.url} srcSet={small?undefined:variants.map(v=>v.url+" "+v.width+"w").join(", ")} sizes={sizes} width={image.width} height={image.height} alt={item.caption||"Photo de la cagnotte"} loading={priority?"eager":"lazy"} fetchPriority={priority?"high":"auto"} decoding="async" className={"h-full w-full "+(contain?"object-contain":"object-cover")}/>;
}
export function CampaignGallery({items,legacyCover}:{items:CampaignMedia[];legacyCover:string}){
 const [active,setActive]=useState(0);
 const [open,setOpen]=useState(false);
 const dialog=useRef<HTMLDialogElement>(null);
 useEffect(()=>{if(open&&!dialog.current?.open)dialog.current?.showModal();else if(!open&&dialog.current?.open)dialog.current.close()},[open]);
 const item=items[active]||items[0];
 const move=(delta:number)=>setActive(i=>(i+delta+items.length)%items.length);
 if(!item)return legacyCover?<img src={legacyCover} alt="Illustration de la cagnotte" decoding="async" referrerPolicy="no-referrer" className="aspect-video w-full rounded-3xl object-cover"/>:<div className="grid aspect-video place-content-center justify-items-center gap-2 rounded-3xl bg-[#eaf3dc] text-[#51732a]"><MageIcon name="heart" className="size-12"/><span className="text-sm">Cagnotte solidaire</span></div>;
 return <section aria-label="Galerie de la cagnotte" className="grid gap-3">
  <button type="button" onClick={()=>setOpen(true)} className="relative aspect-video overflow-hidden rounded-3xl bg-secondary text-left" aria-label="Agrandir la photo">
   <Photo item={item} sizes="(min-width: 1024px) 60vw, 100vw" priority/>
   <span className="absolute bottom-3 right-3 rounded-xl bg-black/75 px-3 py-2 text-xs text-white">{active+1} / {items.length}</span>
  </button>
  {item.caption&&<p className="text-sm text-muted-foreground">{item.caption}</p>}
  {items.length>1&&<div className="flex gap-2 overflow-x-auto pb-2">{items.map((photo,i)=><button key={photo.id} aria-label={"Afficher la photo "+(i+1)} aria-pressed={i===active} onClick={()=>setActive(i)} type="button" className={"aspect-[4/3] w-24 shrink-0 overflow-hidden rounded-xl border-2 "+(i===active?"border-[#51732a]":"border-transparent")}><Photo item={photo} sizes="96px" small/></button>)}</div>}
  <dialog ref={dialog} onClose={()=>setOpen(false)} onKeyDown={e=>{if(e.key==="ArrowLeft")move(-1);if(e.key==="ArrowRight")move(1)}} className="fixed inset-0 m-auto max-h-[95dvh] w-[min(94vw,1100px)] rounded-2xl bg-[#131513] p-4 text-white backdrop:bg-black/80" aria-label="Visionneuse de photographies">
   <div className="mb-3 flex items-center justify-between gap-3"><span>{active+1} / {items.length}</span><Button variant="outline" onClick={()=>setOpen(false)} className="text-foreground" aria-label="Fermer"><MageIcon name="close" className="size-5"/>Fermer</Button></div>
   {open&&<div className="h-[min(65dvh,640px)]"><Photo item={item} sizes="94vw" contain priority/></div>}
   {items.length>1&&<div className="mt-3 flex justify-between"><Button variant="outline" onClick={()=>move(-1)} className="text-foreground">Précédente</Button><Button variant="outline" onClick={()=>move(1)} className="text-foreground">Suivante</Button></div>}
   {item.caption&&<p className="mt-3 text-sm">{item.caption}</p>}
  </dialog>
 </section>
}
