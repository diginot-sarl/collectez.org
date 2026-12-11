"use client";
import {useRef,useState} from "react";
import {Button} from "@/components/ui/button";
import {avatarAction,type AccountUser} from "@/lib/account-client";
export function AvatarEditor({user,onChange}:{user:AccountUser;onChange:(user:AccountUser)=>void}){
 const input=useRef<HTMLInputElement>(null);
 const [version,setVersion]=useState(0);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 async function save(file?:File){
  if(busy)return;
  if(file&&file.size>10*1024*1024){setError("L’image doit faire moins de 10 Mo.");return}
  setBusy(true);setError("");
  try{const session=await avatarAction(file);if(!session.user)throw new Error("Connexion requise.");onChange(session.user);setVersion(v=>v+1)}catch(e){setError(e instanceof Error?e.message:"Action impossible.")}finally{setBusy(false);if(input.current)input.current.value=""}
 }
 return <div className="mt-5"><div className="flex flex-wrap items-center gap-4">
 <div className="grid size-20 shrink-0 place-items-center overflow-hidden rounded-full bg-[#E8F4CC] text-xl font-bold text-[#173B2C]">{user.has_avatar?<img src={"/api/v1/account/avatar?v="+version} alt="Votre photo de profil" className="size-full object-cover"/>:(user.first_name[0]||"")+(user.last_name[0]||"")}</div>
 <div className="flex flex-wrap gap-2"><input ref={input} type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={e=>{const file=e.target.files?.[0];if(file)void save(file)}}/><Button type="button" variant="outline" disabled={busy} onClick={()=>input.current?.click()}>{busy?"Traitement…":"Choisir une photo"}</Button>{user.has_avatar&&<Button type="button" variant="outline" disabled={busy} onClick={()=>void save()}>Supprimer</Button>}</div>
 </div><p className="mt-2 text-xs text-muted-foreground">JPEG, PNG ou WebP, 10 Mo maximum. Compression automatique.</p>{error&&<p role="alert" className="mt-2 text-sm text-red-800">{error}</p>}</div>
}
