"use client";
import Link from "next/link";
import {useRouter} from "next/navigation";
import {useState,type FormEvent} from "react";
import {Button} from "@/components/ui/button";
import {Input} from "@/components/ui/input";
import {accountAction} from "@/lib/account-client";
export function AuthForm({mode}:{mode:"signup"|"login"}){
 const signup=mode==="signup";
 const router=useRouter();
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 async function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault();if(busy)return;
  const form=new FormData(e.currentTarget);
  const data=Object.fromEntries([...form.entries()].map(([k,v])=>[k,String(v)]));
  if(signup&&data.password!==data.confirm){setError("Les mots de passe ne correspondent pas.");return;}
  delete data.confirm;
  setBusy(true);setError("");
  try{await accountAction(mode,data);router.replace("/my-account");router.refresh()}catch(e){setError(e instanceof Error?e.message:"Erreur de connexion.")}finally{setBusy(false)}
 }
 return <main className="shell section"><div className="mx-auto grid max-w-5xl overflow-hidden rounded-[28px] border border-border bg-card lg:grid-cols-2">
 <aside className="hidden flex-col justify-end gap-4 bg-[#173B2C] p-12 text-white lg:flex"><p className="text-sm text-[#C5E979]">La solidarité nous rassemble.</p><h2 className="text-5xl font-bold tracking-tight">Chaque geste compte.</h2><p className="text-white/80">Votre espace pour porter les causes qui vous tiennent à cœur.</p></aside>
 <div className="p-7 md:p-12"><h1 className="text-3xl font-bold tracking-tight">{signup?"Créer un compte":"Connexion"}</h1><p className="mt-2 text-sm text-muted-foreground">{signup?"Rejoignez la communauté collectez.org.":"Retrouvez votre espace personnel."}</p>
 <form onSubmit={submit} className="mt-7 grid gap-4">
 {signup&&<div className="grid gap-4 sm:grid-cols-2"><label className="grid gap-2 text-sm font-medium">Prénom<Input name="first_name" required maxLength={150} autoComplete="given-name"/></label><label className="grid gap-2 text-sm font-medium">Nom<Input name="last_name" required maxLength={150} autoComplete="family-name"/></label></div>}
 <label className="grid gap-2 text-sm font-medium">Adresse email<Input name="email" type="email" required maxLength={254} autoComplete="email" placeholder="vous@exemple.com"/></label>
 <label className="grid gap-2 text-sm font-medium">Mot de passe<Input name="password" type="password" required minLength={signup?8:undefined} maxLength={256} autoComplete={signup?"new-password":"current-password"}/></label>
 {signup&&<label className="grid gap-2 text-sm font-medium">Confirmer le mot de passe<Input name="confirm" type="password" required minLength={8} maxLength={256} autoComplete="new-password"/></label>}
 {!signup&&<Link href="/forgot-password" className="text-sm font-medium underline">Mot de passe oublié ?</Link>}
 {error&&<p role="alert" className="rounded-xl bg-red-50 p-3 text-sm text-red-800">{error}</p>}
 <Button disabled={busy} type="submit" size="lg">{busy?"Veuillez patienter…":signup?"Créer mon compte":"Se connecter"}</Button>
 </form><p className="mt-5 text-sm text-muted-foreground">{signup?"Déjà inscrit ?":"Pas encore de compte ?"} <Link className="font-semibold text-foreground underline" href={signup?"/login":"/signup"}>{signup?"Se connecter":"S’inscrire"}</Link></p></div></div></main>
}
