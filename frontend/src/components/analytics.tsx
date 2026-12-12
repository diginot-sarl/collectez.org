"use client";
import {useEffect,useState} from "react";
import {usePathname,useSearchParams} from "next/navigation";
import {Button} from "@/components/ui/button";
import {analyticsPage,chooseAnalytics,readChoice,enabled,activate} from "@/lib/analytics-client";
export function Analytics(){
 const pathname=usePathname(),query=useSearchParams().toString(),[choice,setChoice]=useState<"yes"|"no"|null>(null),[ready,setReady]=useState(false),[settings,setSettings]=useState(false);
 useEffect(()=>{setChoice(readChoice());setReady(true);const open=()=>setSettings(true);window.addEventListener("collectez:privacy",open);const storage=()=>{const v=readChoice();if(v)chooseAnalytics(v);else chooseAnalytics("no");setChoice(v)};window.addEventListener("storage",storage);return()=>{window.removeEventListener("collectez:privacy",open);window.removeEventListener("storage",storage)}},[]);
 useEffect(()=>{if(!ready||!enabled)return;let active=true;const update=()=>void activate(choice==="yes",pathname,()=>active);update();window.addEventListener("hashchange",update);return()=>{active=false;window.removeEventListener("hashchange",update)}},[ready,choice,pathname,query]);
 function decide(value:"yes"|"no"){chooseAnalytics(value);setChoice(value);setSettings(false)}
 if(!ready||!enabled||!analyticsPage(pathname))return null;
 if(choice!==null&&!settings)return null;
 return <aside role="region" aria-label="Préférences de confidentialité" className="fixed bottom-3 left-3 right-3 z-50 mx-auto max-w-xl rounded-2xl border border-border bg-card p-5 shadow-lg print:hidden"><h2 className="font-semibold">Mesure d’audience</h2><p className="mt-2 text-sm text-muted-foreground">Les statistiques facultatives nous aident à améliorer les pages publiques. Elles ne sont pas nécessaires pour contribuer ou utiliser votre compte.</p><a href="/privacy" className="mt-2 inline-block text-xs underline">Politique de confidentialité</a><div className="mt-4 flex flex-wrap gap-2"><Button variant="outline" onClick={()=>decide("no")}>Refuser</Button><Button onClick={()=>decide("yes")}>Accepter</Button></div></aside>
}
export function AnalyticsPreferences(){return enabled?<Button variant="outline" onClick={()=>window.dispatchEvent(new Event("collectez:privacy"))}>Préférences de mesure d’audience</Button>:<p className="text-sm text-muted-foreground">La mesure d’audience est désactivée sur cette instance.</p>}
