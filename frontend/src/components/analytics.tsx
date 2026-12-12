"use client";
import {useEffect} from "react";
import {getApp,getApps,initializeApp} from "firebase/app";

export function Analytics() {
 useEffect(() => {
  if(process.env.NEXT_PUBLIC_ANALYTICS_ENABLED !== "true" || !process.env.NEXT_PUBLIC_FIREBASE_API_KEY) return;
  // Email action links may contain sensitive fragments. Do not initialize here.
  if (/^\/(verify-email|reset-password|forgot-password|accept-invitation|login|signup|my-account|organizations|payment|backoffice)(\/|$)/.test(window.location.pathname) || window.location.hash.includes("token=")) return;
  // Explicit deployment enablement only after privacy configuration has been reviewed.
  // Disable automatic page views; never forward query strings or account/payment routes.
  let cancelled=false;
  void import("firebase/analytics").then(async ({isSupported,initializeAnalytics})=>{
   if(!(await isSupported()) || cancelled) return;
   const app=getApps().length?getApp():initializeApp({
    apiKey:process.env.NEXT_PUBLIC_FIREBASE_API_KEY,
    authDomain:process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN,
    projectId:process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID,
    storageBucket:process.env.NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET,
    messagingSenderId:process.env.NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,
    appId:process.env.NEXT_PUBLIC_FIREBASE_APP_ID,
    measurementId:process.env.NEXT_PUBLIC_FIREBASE_MEASUREMENT_ID,
   });
   initializeAnalytics(app,{config:{send_page_view:false,allow_google_signals:false,allow_ad_personalization_signals:false}});
  }).catch(()=>{/* Analytics must not block the application. */});
  return ()=>{cancelled=true};
 },[]);
 return null;
}
