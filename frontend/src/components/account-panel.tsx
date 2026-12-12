"use client";
import Link from "next/link";
import {useRouter} from "next/navigation";
import {useEffect,useState,type FormEvent} from "react";
import {getSession,accountAction,type AccountUser} from "@/lib/account-client";
import {Input} from "@/components/ui/input";
import {PersonalExport} from "@/components/personal-export";
import {AvatarEditor} from "@/components/avatar-editor";
import {PersonalHistory} from "@/components/personal-history";
import {Button} from "@/components/ui/button";
export function AccountPanel(){
 const router=useRouter();
 const [user,setUser]=useState<AccountUser|null>(null);
 const [loading,setLoading]=useState(true);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const [message,setMessage]=useState("");
 async function resend(){setBusy(true);setError("");setMessage("");try{await accountAction("verification/resend");setMessage("Un lien de confirmation a été envoyé. Vérifiez votre boîte email.")}catch(e){setError(e instanceof Error?e.message:"Envoi impossible.")}finally{setBusy(false)}}
 useEffect(()=>{let active=true;getSession().then(s=>{if(!active)return;if(!s.user){router.replace("/login");return}setUser(s.user)}).catch(()=>{if(active)setError("Impossible de charger votre compte.")}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[router]);
 async function save(e:FormEvent<HTMLFormElement>,path:string){
  e.preventDefault();if(busy)return;
  const form=e.currentTarget;
  const data=Object.fromEntries([...new FormData(form).entries()].map(([k,v])=>[k,String(v)]));
  if(path==="password"&&data.password!==data.confirm){setError("Les mots de passe ne correspondent pas.");return}
  delete data.confirm;setBusy(true);setError("");setMessage("");
  try{const session=await accountAction(path,data);if(!session.user){router.replace("/login");return}setUser(session.user);setMessage(path==="profile"?"Profil enregistré.":"Mot de passe modifié.");if(path==="password")form.reset()}catch(e){setError(e instanceof Error?e.message:"Une erreur est survenue.")}finally{setBusy(false)}
 }
 async function signout(){setBusy(true);setError("");try{await accountAction("logout");setUser(null);router.replace("/login");router.refresh()}catch(e){setError(e instanceof Error?e.message:"Déconnexion impossible.")}finally{setBusy(false)}}
 if(loading)return <main className="shell section"><p role="status">Chargement de votre espace…</p></main>
 if(!user)return <main className="shell section"><p role="status">{error||"Connexion requise."}</p><Button asChild className="mt-4"><Link href="/login">Se connecter</Link></Button></main>
 return <main className="shell section"><div className="flex flex-wrap items-end justify-between gap-4"><div><p className="text-sm font-medium text-[#51732a]">Espace personnel</p><h1 className="mt-2 text-4xl font-bold tracking-tight">Bonjour, {user.first_name||"bienvenue"}.</h1><p className="mt-2 text-muted-foreground">{user.email}</p></div><div className="flex flex-wrap gap-2">{user.can_access_backoffice&&<Button asChild variant="outline"><a href="/backoffice">Administration</a></Button>}<Button asChild><Link href="/my-account/organizations">Mes organisations</Link></Button><Button variant="outline" disabled={busy} onClick={signout}>Déconnexion</Button></div></div>
 {!user.email_verified?<section className="mt-6 flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[#D7E6B5] bg-[#F0F6E4] p-5"><div><h2 className="font-semibold">Confirmez votre adresse email</h2><p className="mt-1 text-sm text-muted-foreground">Consultez votre boîte de réception ou demandez un nouveau lien.</p></div><Button onClick={resend} disabled={busy} variant="outline">Renvoyer le lien</Button></section>:<p className="mt-4 text-sm font-medium text-[#51732a]">Adresse email vérifiée</p>}
 <div className="mt-8 grid gap-6 lg:grid-cols-2">
 <section className="rounded-3xl border border-border bg-card p-7"><h2 className="text-xl font-bold">Mon profil</h2><AvatarEditor key={user.id} user={user} onChange={setUser}/><form className="mt-5 grid gap-4" onSubmit={e=>save(e,"profile")}><label className="grid gap-2 text-sm font-medium">Prénom<Input name="first_name" defaultValue={user.first_name} required maxLength={150}/></label><label className="grid gap-2 text-sm font-medium">Nom<Input name="last_name" defaultValue={user.last_name} required maxLength={150}/></label><label className="grid gap-2 text-sm font-medium">Téléphone<Input name="phone" type="tel" defaultValue={user.phone} placeholder="+243…" maxLength={13} autoComplete="tel"/></label><Button disabled={busy} type="submit">Enregistrer</Button></form></section>
 <section className="rounded-3xl border border-border bg-card p-7"><h2 className="text-xl font-bold">Sécurité du compte</h2><form className="mt-5 grid gap-4" onSubmit={e=>save(e,"password")}><label className="grid gap-2 text-sm font-medium">Mot de passe actuel<Input name="current_password" type="password" required maxLength={256} autoComplete="current-password"/></label><label className="grid gap-2 text-sm font-medium">Nouveau mot de passe<Input name="password" type="password" required minLength={8} maxLength={256} autoComplete="new-password"/></label><label className="grid gap-2 text-sm font-medium">Confirmer<Input name="confirm" type="password" required minLength={8} maxLength={256} autoComplete="new-password"/></label><Button disabled={busy} type="submit">Modifier le mot de passe</Button></form></section>
 </div><PersonalExport/><div className="mt-6 flex flex-wrap gap-3"><Button asChild variant="outline"><Link href="/my-account/notifications">Notifications</Link></Button><Button asChild variant="outline"><Link href="/my-account/support">Mes demandes d’assistance</Link></Button></div><PersonalHistory/>{error&&<p role="alert" className="mt-4 rounded-xl bg-red-50 p-3 text-red-800">{error}</p>}{message&&<p role="status" className="mt-4 rounded-xl bg-secondary p-3">{message}</p>}</main>
}
