"use client";
import {getApp,getApps,initializeApp} from "firebase/app";
import type {Analytics} from "firebase/analytics";
export const enabled=process.env.NEXT_PUBLIC_ANALYTICS_ENABLED==="true"&&process.env.NEXT_PUBLIC_ANALYTICS_CONFIG_REVIEWED==="true"&&!!process.env.NEXT_PUBLIC_FIREBASE_API_KEY;
const key="collectez:analytics:v1";
type Choice="yes"|"no"|null;
export function readChoice():Choice{try{const v=localStorage.getItem(key);return v==="yes"||v==="no"?v:null}catch{return null}}
let memoryChoice:Choice=null;
let instance:Analytics|null=null;
let sdk:typeof import("firebase/analytics")|null=null;
let loading:Promise<void>|null=null;
let lastPage="";
export function chooseAnalytics(value:"yes"|"no"){memoryChoice=value;try{localStorage.setItem(key,value)}catch{}if(value==="no"){if(instance&&sdk){sdk.setAnalyticsCollectionEnabled(instance,false);sdk.setConsent({analytics_storage:"denied",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"})}lastPage=""}}
export function analyticsPage(path:string):string|null{
 if(["/","/campaigns","/how-it-works","/about","/faq","/privacy","/terms"].includes(path))return path;
 if(/^\/campaigns\/[a-z0-9-]+\/?$/.test(path)||/^\/(?:@|%40)[a-z0-9-]+\/[a-z0-9-]+\/?$/.test(path))return "/campaign-detail";
 if(/^\/o\/[a-z0-9-]+\/?$/.test(path))return "/organization-profile";
 return null;
}
function clean(){return !window.location.search&&!window.location.hash&&!!analyticsPage(window.location.pathname)}
function allowed(){return enabled&&(memoryChoice??readChoice())==="yes"&&clean()}
function initialize(){
 if(loading)return loading;
 loading=(async()=>{
  const api=await import("firebase/analytics");if(!(await api.isSupported())||!allowed())return;
  const app=getApps().length?getApp():initializeApp({apiKey:process.env.NEXT_PUBLIC_FIREBASE_API_KEY,authDomain:process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,projectId:process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,storageBucket:process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,messagingSenderId:process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,appId:process.env.NEXT_PUBLIC_FIREBASE_APP_ID,measurementId:process.env.NEXT_PUBLIC_FIREBASE_MEASUREMENT_ID});
  sdk=api;
  instance=api.initializeAnalytics(app,{config:{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:window.location.origin+(analyticsPage(window.location.pathname)||"/"),page_referrer:"",page_title:"collectez.org"}});
  api.setConsent({analytics_storage:"granted",ad_storage:"denied",ad_user_data:"denied",ad_personalization:"denied"});
  api.setAnalyticsCollectionEnabled(instance,allowed());
 })().catch(()=>{}).finally(()=>{loading=null});
 return loading;
}
export async function activate(consent:boolean,path:string,current:()=>boolean){
 if(!consent||!analyticsPage(path)||!allowed()){if(instance&&sdk)sdk.setAnalyticsCollectionEnabled(instance,false);lastPage="";return}
 if(!instance)await initialize();
 if(!current()||!instance||!sdk||!allowed()||window.location.pathname!==path)return;
 sdk.setAnalyticsCollectionEnabled(instance,true);
 if(lastPage!==path){lastPage=path;analyticsEvent("page_view")}
}
type EventName="page_view"|"campaign_create_click"|"contribution_click"|"share_click";
export function analyticsEvent(event:EventName){
 if(!instance||!sdk||!allowed())return;
 const page=analyticsPage(window.location.pathname);if(!page)return;
 const params={page_location:window.location.origin+page,page_title:"collectez.org "+page,page_referrer:"",page_group:page};
 if(event==="page_view")sdk.logEvent(instance,"page_view",params);
 else sdk.logEvent(instance,event,params);
}
