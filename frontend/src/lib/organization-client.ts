import {getSession,personalRequest} from "@/lib/account-client";
export type Organization={id:number;name:string;handle:string|null;description:string;logo_url:string|null;role:string;role_label:string;can_edit:boolean;can_manage_members:boolean;campaign_count?:number};
export type Member={id:number;name:string;email?:string;role:string;role_label:string;can_manage:boolean;is_self:boolean};
export type Page<T>={results:T[];page:number;pages:number;count:number};
export function orgList(page=1){return personalRequest<Page<Organization>>("organizations?page="+page)}
export function orgDetail(id:number){return personalRequest<Organization>("organizations/"+id)}
export function orgMembers(id:number,page=1){return personalRequest<Page<Member>>("organizations/"+id+"/members?page="+page)}
export async function orgAction<T>(path:string,data?:Record<string,string>|FormData,method="POST"){
 const session=await getSession();
 const headers:Record<string,string>={"X-CSRFToken":session.csrf_token};
 if(data&&!(data instanceof FormData))headers["Content-Type"]="application/json";
 return personalRequest<T>("organizations"+path,{method,headers,body:data instanceof FormData?data:data?JSON.stringify(data):undefined});
}
