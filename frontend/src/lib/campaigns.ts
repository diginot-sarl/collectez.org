import "server-only";
export type MediaVariant = {width:number;height:number;size:number;url:string};
export type CampaignMedia = {id:string;caption:string;position:number;variants:MediaVariant[]};
export type Campaign = {slug:string;title:string;description:string;goal:string;collected:string;contributor_count:number;currency:"CDF"|"USD";cover_url:string;category:string;organization:string|null;organization_handle:string|null;published_at:string;gallery:CampaignMedia[]};
export type Category = {slug:string;name:string};
export type CampaignPage = {count:number;next:string|null;previous:string|null;results:Campaign[]};
export type CatalogQuery = {q?:string;category?:string;sort?:string;page?:string;organization?:string};
const api=(process.env.API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");
export async function getCatalog(query:CatalogQuery={}):Promise<CampaignPage|null>{
 const params=new URLSearchParams();
 for(const [key,value] of Object.entries(query)){if(value)params.set(key,value)}
 try{
  const r=await fetch(api+"/campaigns/?"+params.toString(),{cache:"no-store",signal:AbortSignal.timeout(8000)});
  if(r.status===404 && query.page && query.page!=="1")return getCatalog({...query,page:"1"});
  if(!r.ok)return null;
  const data=await r.json();
  return Array.isArray(data.results)?data:null;
 }catch{return null;}
}
export async function getCampaigns():Promise<Campaign[]|null>{return (await getCatalog())?.results??null}
export async function getCategories():Promise<Category[]|null>{
 try{const r=await fetch(api+"/categories/",{cache:"no-store",signal:AbortSignal.timeout(8000)});if(!r.ok)return null;const data=await r.json();return Array.isArray(data)?data:null;}catch{return null;}
}
export async function getCampaign(slug:string):Promise<Campaign|null>{
 const r=await fetch(api+"/campaigns/"+encodeURIComponent(slug)+"/",{cache:"no-store",signal:AbortSignal.timeout(8000)});
 if(r.status===404)return null;
 if(!r.ok)throw new Error("API indisponible");
 return r.json();
}
export function money(amount:string,currency:string){return new Intl.NumberFormat("fr-CD",{style:"currency",currency}).format(Number(amount))}

export type PublicOrganization={name:string;handle:string;description:string;logo_url:string|null};
export async function getOrganization(handle:string):Promise<PublicOrganization|null>{
 const res=await fetch(api+"/public/organizations/"+encodeURIComponent(handle)+"/",{cache:"no-store",signal:AbortSignal.timeout(8000)});
 if(res.status===404)return null;
 if(!res.ok)throw new Error("API indisponible");
 return res.json();
}

export function publicCampaignPath(c:Pick<Campaign,"organization_handle"|"slug">){return c.organization_handle?"/@"+encodeURIComponent(c.organization_handle)+"/"+encodeURIComponent(c.slug):"/campaigns/"+encodeURIComponent(c.slug)}
