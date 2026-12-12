import {getSession,AccountError} from "@/lib/account-client";
import type {CampaignMedia,Category} from "@/lib/campaigns";
export type Draft={id:number;title:string;description:string;category:string;category_name:string;goal:string;currency:string;reception_phone:string;organization_id:number|null;status:string;slug:string;gallery:CampaignMedia[]};
export type DraftFields={title:string;description:string;category:string;goal:string;currency:string;reception_phone:string};
export async function manageRequest<T>(path:string,method="GET",data?:object|FormData):Promise<T>{
 const headers:Record<string,string>={};
 if(method!=="GET"){headers["X-CSRFToken"]=(await getSession()).csrf_token;if(data&&!(data instanceof FormData))headers["Content-Type"]="application/json"}
 const res=await fetch("/api/v1/manage/campaigns"+path,{method,headers,credentials:"same-origin",cache:"no-store",body:data instanceof FormData?data:data?JSON.stringify(data):undefined});
 const body=await res.json().catch(()=>null);
 if(!res.ok){const errors=body?.errors;throw new AccountError(body?.detail||(errors?Object.values(errors).flat().join(" "):body?.image?.join(" "))||"Action impossible.",res.status)}
 return body as T;
}
export async function categories():Promise<Category[]>{
 const r=await fetch("/api/v1/categories",{cache:"no-store"});if(!r.ok)throw new Error("Catégories indisponibles.");return r.json();
}
