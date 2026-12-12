import type {MetadataRoute} from "next";
import {siteOrigin,indexable} from "@/lib/seo";
export const dynamic="force-dynamic";
type Entry={slug:string;organization_handle:string|null;published_at:string|null};
export default async function sitemap():Promise<MetadataRoute.Sitemap>{
 if(!indexable)return [];
 const api=(process.env.API_BASE_URL||"http://127.0.0.1:8000/api/v1").replace(/\/+$/,"");
 const r=await fetch(api+"/seo/urls/",{cache:"no-store",signal:AbortSignal.timeout(8000)});
 if(!r.ok)throw Error("Public sitemap unavailable");
 const data=await r.json() as {campaigns:Entry[];organizations:string[]};
 return [...["/","/campaigns","/about","/faq","/how-it-works","/privacy","/terms"].map(path=>({url:siteOrigin+path})),...data.organizations.map(handle=>({url:siteOrigin+"/o/"+encodeURIComponent(handle)})),...data.campaigns.map(c=>({url:siteOrigin+(c.organization_handle?"/@"+encodeURIComponent(c.organization_handle)+"/":"/campaigns/")+encodeURIComponent(c.slug),...(c.published_at?{lastModified:c.published_at}:{})}))];
}
