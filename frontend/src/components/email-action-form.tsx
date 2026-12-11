"use client";
import Link from "next/link";
import {useEffect,useState,type FormEvent} from "react";
import {Button} from "@/components/ui/button";
import {Input} from "@/components/ui/input";
import {accountAction,AccountError} from "@/lib/account-client";
type Mode="forgot"|"reset"|"verify";
export function EmailActionForm({mode}:{mode:Mode}){
 const [credentials,setCredentials]=useState<{uid:string;token:string}|null>(null);
 const [ready,setReady]=useState(mode==="forgot");
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [success,setSuccess]=useState(false);
 const [needsLogin,setNeedsLogin]=useState(false);
 useEffect(()=>{
   if(mode==="forgot")return;
   const params=new URLSearchParams(window.location.hash.slice(1));
   const uid=params.get("uid"),token=params.get("token");
   if(uid&&token)setCredentials({uid,token});
   // Remove tokens before any subsequent navigation or telemetry.
   window.history.replaceState(window.history.state,"",window.location.pathname);
   setReady(true);
 },[mode]);
 async function submit(e:FormEvent<HTMLFormElement>){
   e.preventDefault();if(busy)return;
   const data=Object.fromEntries([...new FormData(e.currentTarget).entries()].map(([k,v])=>[k,String(v)]));
   if(mode==="reset"&&data.password!==data.confirm){setError("Les mots de passe ne correspondent pas.");return}
   if(mode!=="forgot"&&!credentials){setError("Lien manquant. Demandez un nouveau lien.");return}
   delete data.confirm;
   setBusy(true);setError("");setNeedsLogin(false);
   try{
     await accountAction(mode==="forgot"?"password/forgot":mode==="reset"?"password/reset":"verification/confirm",{...data,...(credentials||{})});
     setSuccess(true);setCredentials(null);
   }catch(e){
     if(mode==="verify"&&e instanceof AccountError&&e.status===401){setNeedsLogin(true);setError("Connectez-vous dans un autre onglet au compte concerné, puis réessayez ici.")}
     else setError(e instanceof Error?e.message:"Une erreur est survenue.");
   }finally{setBusy(false)}
 }
 const title=mode==="forgot"?"Mot de passe oublié ?":mode==="reset"?"Nouveau mot de passe":"Confirmer mon email";
 return <main className="shell section"><section className="mx-auto max-w-lg rounded-3xl border border-border bg-card p-7 md:p-10"><h1 className="text-3xl font-bold tracking-tight">{title}</h1>
 <p className="mt-3 text-sm text-muted-foreground">{mode==="forgot"?"Saisissez l’adresse email associée à votre compte.":mode==="reset"?"Choisissez un nouveau mot de passe sécurisé.":"Confirmez votre adresse email pour votre compte collectez.org."}</p>
 {success?<div className="mt-6 rounded-xl bg-secondary p-4" role="status">{mode==="forgot"?"Si un compte correspond à cette adresse, vous recevrez un lien de réinitialisation.":mode==="reset"?"Votre mot de passe a été modifié.":"Votre adresse email est vérifiée."}</div>:<form onSubmit={submit} className="mt-6 grid gap-4">
 {mode==="forgot"&&<label className="grid gap-2 text-sm font-medium">Adresse email<Input name="email" type="email" required maxLength={254} autoComplete="email"/></label>}
 {mode==="reset"&&<><label className="grid gap-2 text-sm font-medium">Nouveau mot de passe<Input name="password" type="password" required minLength={8} maxLength={256} autoComplete="new-password"/></label><label className="grid gap-2 text-sm font-medium">Confirmation<Input name="confirm" type="password" required minLength={8} maxLength={256} autoComplete="new-password"/></label></>}
 {ready&&mode!=="forgot"&&!credentials&&<p role="alert" className="text-sm text-red-800">Lien manquant ou invalide. Demandez un nouveau lien.</p>}
 {error&&<p role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-800">{error}</p>}
 {needsLogin&&<Link href="/login" target="_blank" rel="noopener noreferrer" className="text-sm underline">Ouvrir la connexion</Link>}
 <Button type="submit" disabled={busy||!ready||(mode!=="forgot"&&!credentials)}>{busy?"Veuillez patienter…":mode==="forgot"?"Envoyer le lien":mode==="reset"?"Modifier mon mot de passe":"Confirmer mon email"}</Button></form>}
 <div className="mt-5 flex flex-wrap gap-4 text-sm"><Link className="underline" href={mode==="verify"?"/my-account":"/login"}>{mode==="verify"?"Mon compte":"Retour à la connexion"}</Link>{mode==="reset"&&<Link className="underline" href="/forgot-password">Demander un nouveau lien</Link>}</div></section></main>
}
