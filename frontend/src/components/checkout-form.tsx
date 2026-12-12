"use client";
import {useEffect,useRef,useState,type FormEvent} from "react";
import {Button} from "@/components/ui/button";
import {Input} from "@/components/ui/input";
import {getSession} from "@/lib/account-client";

type Intent={reference:string;amount:string;currency:string;state:"creating"|"ready"|"uncertain"|"rejected"|"succeeded"|"failed"|"cancelled"|"expired";environment:"uat";checkout_url?:string;can_reconcile:boolean;can_cancel:boolean};
const terminal=(state:Intent["state"])=>["succeeded","rejected","failed","cancelled","expired"].includes(state);
type Bootstrap={environment:"uat";currency:string;minimum_amount:string;active_intent:Intent|null};
type Attempt={key:string;amount:string;reference?:string};
type Modal={open:(options:{checkoutUrl:string;onSuccess:()=>void;onCancel:()=>void;onError:()=>void})=>void};
declare global {interface Window {ePayLink?:Modal}}
let loadingSdk:Promise<Modal>|null=null;
function sdk(){
 if(window.ePayLink?.open)return Promise.resolve(window.ePayLink);
 if(!loadingSdk)loadingSdk=new Promise<Modal>((resolve,reject)=>{
  const script=document.createElement("script");
  script.src="https://checkout-uat.epaie.link/epaylink.js";
  script.async=true;script.referrerPolicy="no-referrer";
  const timeout=window.setTimeout(()=>fail(),10000);
  function fail(){clearTimeout(timeout);script.remove();loadingSdk=null;reject(new Error("La modale ePayLink est indisponible."))}
  script.onload=()=>{clearTimeout(timeout);if(window.ePayLink?.open)resolve(window.ePayLink);else fail()};
  script.onerror=fail;document.head.appendChild(script);
 });
 return loadingSdk;
}
function safeCheckout(value?:string){if(!value)return false;try{const u=new URL(value);return u.origin==="https://checkout-uat.epaie.link"&&!u.username&&!u.password}catch{return false}}
async function api<T>(path:string,init?:RequestInit):Promise<T>{
 const r=await fetch("/api/v1/"+path,{...init,cache:"no-store",credentials:"same-origin",signal:init?.signal??AbortSignal.timeout(45000)});
 const body=await r.json().catch(()=>null);
 if(!r.ok&&!(r.status===502&&body?.state==="rejected"))throw new Error(body?.detail||"Service temporairement indisponible.");
 return body as T;
}
export function CheckoutForm({slug,currency}:{slug:string;currency:string}){
 const storageKey="collectez:uat:"+slug;
 const [config,setConfig]=useState<Bootstrap|null>(null),[amount,setAmount]=useState(""),[intent,setIntent]=useState<Intent|null>(null),[attempt,setAttempt]=useState<Attempt|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(""),[notice,setNotice]=useState(""),[loading,setLoading]=useState(true);
 const inFlight=useRef(false),modalOpen=useRef(false),generation=useRef(0);
 function saveAttempt(a:Attempt|null){setAttempt(a);try{if(a)sessionStorage.setItem(storageKey,JSON.stringify(a));else sessionStorage.removeItem(storageKey)}catch{}}
 useEffect(()=>{
  let alive=true;
  async function load(){
   try{
    const data=await api<Bootstrap>("checkout/"+encodeURIComponent(slug));
    let saved:Attempt|null=null;try{saved=JSON.parse(sessionStorage.getItem(storageKey)||"null")}catch{}
    if(!alive)return;
    setConfig(data);
    if(data.active_intent){setIntent(data.active_intent);setAmount(data.active_intent.amount);try{sessionStorage.setItem(storageKey,JSON.stringify({key:saved?.key||"",amount:data.active_intent.amount,reference:data.active_intent.reference}))}catch{}return}
    if(saved?.reference){
     try{const r=await api<Intent>("payment-intents/"+saved.reference);if(alive){setIntent(r);setAmount(r.amount);setAttempt(saved)}return}catch{if(!alive)return;setError("Impossible de retrouver la tentative précédente. Ne relancez pas un paiement.");setAttempt(saved);setAmount(saved.amount);return}
    }
    if(saved?.key&&saved.amount){setAttempt(saved);setAmount(saved.amount);setNotice("Une demande précédente n’a pas reçu de réponse. Vous pouvez reprendre exactement cette demande.")}
   }catch(e){if(alive)setError(e instanceof Error?e.message:"Paiement indisponible.")}
   finally{if(alive)setLoading(false)}
  }
  void load();return()=>{alive=false;generation.current++};
 },[slug,storageKey]);
 async function refresh(reference:string){const r=await api<Intent>("payment-intents/"+reference);setIntent(r);return r}
 async function poll(reference:string){
  const current=++generation.current;
  for(let i=0;i<12;i++){
   if(current!==generation.current)return;
   try{const r=await api<Intent>("payment-intents/"+reference,{signal:AbortSignal.timeout(5000)});if(current!==generation.current)return;setIntent(r);if(terminal(r.state)){setNotice("");return}}
   catch{}
   await new Promise(r=>setTimeout(r,2500));
  }
  if(current===generation.current)setNotice("Confirmation non reçue. Actualisez le statut avant toute nouvelle tentative.");
 }
 async function openModal(row:Intent){
  if(modalOpen.current||row.state!=="ready")return;
  modalOpen.current=true;
  try{
   const modal=await sdk();
   const session=await getSession();
   const launched=await api<Intent>("payment-intents/"+row.reference+"/launch",{method:"POST",headers:{"X-CSRFToken":session.csrf_token}});
   if(!safeCheckout(launched.checkout_url))throw new Error("URL de paiement invalide.");
   const checkoutUrl=launched.checkout_url!;
   setIntent({...launched,checkout_url:undefined});
   function callback(){modalOpen.current=false;setNotice("Vérification auprès du serveur. Le résultat de la modale ne confirme pas le paiement.");void poll(row.reference)}
   modal.open({checkoutUrl,onSuccess:callback,onCancel:callback,onError:callback});
  }catch(e){modalOpen.current=false;setError(e instanceof Error?e.message:"Impossible d’ouvrir la modale.")}
 }
 async function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault();if(inFlight.current||!config||intent)return;
  inFlight.current=true;setBusy(true);setError("");setNotice("");
  let a=attempt;
  try{
   if(!a){a={key:crypto.randomUUID(),amount:amount.trim()};saveAttempt(a)}
   const session=await getSession();
   const r=await api<Intent>("checkout/"+encodeURIComponent(slug),{method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":session.csrf_token,"Idempotency-Key":a.key},body:JSON.stringify({amount:a.amount})});
   saveAttempt({...a,reference:r.reference});setIntent(r);
   if(r.state==="ready")await openModal(r);
   else if(r.state==="creating"||r.state==="uncertain")void poll(r.reference);
  }catch(e){setError(e instanceof Error?e.message:"Réponse inconnue. Reprenez la même demande.");setNotice("La demande conserve sa clé d’idempotence. Ne créez pas une autre tentative.")}
  finally{inFlight.current=false;setBusy(false)}
 }
 async function check(action:"reconcile"|"cancel"="reconcile"){if(!intent||inFlight.current)return;inFlight.current=true;setBusy(true);setError("");generation.current++;try{if(action==="cancel"&&!window.confirm("Demander l’annulation de cette tentative de test ?"))return;if(!intent.can_reconcile){await refresh(intent.reference);return}const s=await getSession();const r=await api<Intent>("payment-intents/"+intent.reference+"/"+action,{method:"POST",headers:{"X-CSRFToken":s.csrf_token}});setIntent(r);setNotice(terminal(r.state)?"Statut vérifié.":"Résultat définitif non disponible. Ne relancez pas le paiement.")}catch(e){setError(e instanceof Error?e.message:"Statut indisponible.")}finally{inFlight.current=false;setBusy(false)}}
 async function resume(){if(!intent||inFlight.current)return;inFlight.current=true;setBusy(true);setError("");generation.current++;try{const r=await refresh(intent.reference);if(r.state==="ready")await openModal(r);else setNotice("Le checkout n’est plus disponible. Vérifiez le statut.")}catch(e){setError(e instanceof Error?e.message:"Statut indisponible.")}finally{inFlight.current=false;setBusy(false)}}
 function reset(){generation.current++;setIntent(null);setAmount("");saveAttempt(null);setNotice("");setError("")}
 return <section className="mx-auto max-w-lg rounded-3xl border border-border bg-card p-7 md:p-10">
 <p className="text-sm font-semibold text-[#51732a]">Environnement de test · UAT</p><h2 className="mt-3 text-3xl font-bold tracking-tight">Votre contribution</h2><p className="mt-3 text-sm text-muted-foreground">Aucun encaissement réel. Les paiements de test ne modifient pas les montants collectés.</p>
 {loading?<p role="status" className="mt-5">Initialisation…</p>:!config?<p className="mt-5 text-sm">Les contributions ne sont pas encore activées pour cette cagnotte.</p>:!intent?<form onSubmit={submit} className="mt-6 grid gap-4"><label className="grid gap-2 text-sm font-medium">Montant ({currency})<Input name="amount" type="number" min={config.minimum_amount} max="999999999999.99" step="0.01" required value={amount} readOnly={!!attempt} onChange={e=>setAmount(e.target.value)}/></label><Button type="submit" size="lg" disabled={busy||!!attempt?.reference}>{busy?"Traitement…":attempt?"Reprendre la demande":"Continuer vers le paiement"}</Button></form>:<div className="mt-6 grid gap-3"><p className="text-2xl font-bold">{new Intl.NumberFormat("fr-CD",{style:"currency",currency:intent.currency}).format(Number(intent.amount))}</p><p role="status" className="rounded-xl bg-secondary p-4 text-sm">{({creating:"Création en cours. Ne relancez pas le paiement.",ready:"Intention disponible. Confirmation serveur en attente.",uncertain:"Paiement en attente de confirmation ou de rapprochement.",rejected:"Création refusée par le prestataire.",succeeded:"Paiement de test confirmé par le serveur.",failed:"Échec vérifié auprès du prestataire.",cancelled:"Annulation vérifiée auprès du prestataire.",expired:"Expiration vérifiée auprès du prestataire."} as const)[intent.state]}</p>{intent.state==="ready"&&<Button disabled={busy} onClick={()=>void resume()}>Ouvrir la modale ePayLink</Button>}{!terminal(intent.state)&&<Button variant="outline" disabled={busy} onClick={()=>void check()}>Vérifier le statut</Button>}{!terminal(intent.state)&&intent.can_cancel&&<Button variant="outline" disabled={busy} onClick={()=>void check("cancel")}>Demander l’annulation</Button>}{terminal(intent.state)&&<Button variant="outline" onClick={reset}>Nouvelle contribution de test</Button>}<p className="break-all text-xs text-muted-foreground">Référence : {intent.reference}</p></div>}
 {error&&<p role="alert" className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-800">{error}</p>}{notice&&<p role="status" className="mt-4 text-sm text-muted-foreground">{notice}</p>}
 <a href={"/campaigns/"+encodeURIComponent(slug)} className="mt-6 block text-center text-sm underline">Retour à la cagnotte</a>
 </section>
}
