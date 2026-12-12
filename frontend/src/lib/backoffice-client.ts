import {getSession,AccountError} from "@/lib/account-client";
export type AdminSession={name:string;sections:string[]};
export type Page<T>={results:T[];page:number;pages:number;count:number};
export type AdminUser={id:number;email:string;first_name:string;last_name:string;is_active:boolean;is_staff:boolean;is_superuser:boolean;email_verified:boolean;date_joined:string;can_change_status:boolean};
export type AdminOrg={id:number;name:string;handle:string|null;member_count:number;campaign_count:number;created_at:string};
export async function adminRequest<T>(path:string,data?:object):Promise<T>{
 const headers:Record<string,string>={};
 if(data){headers["Content-Type"]="application/json";headers["X-CSRFToken"]=(await getSession()).csrf_token}
 const res=await fetch("/api/v1/backoffice/"+path,{method:data?"POST":"GET",headers,body:data?JSON.stringify(data):undefined,credentials:"same-origin",cache:"no-store"});
 const body=await res.json().catch(()=>null);
 if(!res.ok)throw new AccountError(body?.detail||(body?.errors?Object.values(body.errors).flat().join(" "):"Action impossible."),res.status);
 return body as T;
}
