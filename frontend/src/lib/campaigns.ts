import "server-only";
export type Campaign = {slug:string;title:string;description:string;goal:string;collected:string;currency:"CDF"|"USD";cover_url:string;category:string;organization:string|null;published_at:string};
const api=(process.env.API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");
export async function getCampaigns():Promise<Campaign[]|null>{
 try{const r=await fetch(api+"/campaigns/",{cache:"no-store"});if(!r.ok)return null;const data=await r.json();return Array.isArray(data.results)?data.results:null;}catch{return null;}
}
export async function getCampaign(slug:string):Promise<Campaign|null>{
 const r=await fetch(api+"/campaigns/"+encodeURIComponent(slug)+"/",{cache:"no-store"});
 if(r.status===404)return null;
 if(!r.ok)throw new Error("API indisponible");
 return r.json();
}
export function money(amount:string,currency:string){return new Intl.NumberFormat("fr-CD",{style:"currency",currency}).format(Number(amount))}
