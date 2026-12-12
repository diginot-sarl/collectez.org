"use client";
import {analyticsEvent} from "@/lib/analytics-client";
export function TrackedAction({href,event,children,className}:{href:string;event:"campaign_create_click"|"contribution_click";children:React.ReactNode;className?:string}){
 return <a href={href} className={className} onClick={()=>analyticsEvent(event)}>{children}</a>
}
