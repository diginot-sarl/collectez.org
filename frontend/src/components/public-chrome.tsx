"use client";
import {usePathname} from "next/navigation";
import {SiteHeader} from "@/components/site-header";
import {SiteFooter} from "@/components/site-footer";
export function PublicChrome({children}:{children:React.ReactNode}){
 const path=usePathname();const admin=path==="/backoffice"||path.startsWith("/backoffice/");
 return <>{!admin&&<SiteHeader/>}<div id="main-content" tabIndex={-1}>{children}</div>{!admin&&<SiteFooter/>}</>
}
