export type AccountUser={id:number;email:string;first_name:string;last_name:string;phone:string;email_verified:boolean};
export type Session={user:AccountUser|null;csrf_token:string};
export class AccountError extends Error{
 constructor(message:string,public status:number){super(message)}
}
async function request(path:string,init?:RequestInit):Promise<Session>{
 const res=await fetch("/api/v1/auth/"+path,{...init,credentials:"same-origin",cache:"no-store"});
 const body=await res.json().catch(()=>null);
 if(!res.ok){const errors=body?.errors;const msg=errors?Object.values(errors).flat().join(" "):body?.detail;throw new AccountError(msg||"Une erreur est survenue. Réessayez.",res.status)}
 return body as Session;
}
export function getSession(){return request("session")}
export async function accountAction(path:string,data:Record<string,string>={}){
 const session=await getSession();
 return request(path,{method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":session.csrf_token},body:JSON.stringify(data)});
}
