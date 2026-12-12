import "server-only";
import type {Metadata} from "next";
import {publicCampaignPath,type Campaign} from "@/lib/campaigns";
export const siteOrigin=(()=>{
 const u=new URL(process.env.SITE_URL||"https://collectez.org");
 if(!["http:","https:"].includes(u.protocol)||u.username||u.password||u.pathname!=="/"||u.search||u.hash)throw Error("SITE_URL must be an HTTP(S) origin");
 return u.origin;
})();
export const indexable=process.env.SITE_INDEXING_ENABLED==="true";
export const noIndex={index:false,follow:false};
export function pageMetadata(title:string,description:string,path:string,image?:string):Metadata{
 // Only public same-origin media paths; never pass storage URLs or private links.
 const images=image&&/^\/api\/v1\/(?:media|public\/organizations)\//.test(image)&&!/[?#]/.test(image)?[{url:new URL(image,siteOrigin).href}]:[{url:new URL("/brand-social.svg",siteOrigin).href}];
 const summary=description.replace(/\s+/g," ").trim().slice(0,160);
 return {title,description:summary,alternates:{canonical:path},robots:indexable?{index:true,follow:true}:noIndex,
  openGraph:{title,description:summary,url:new URL(path,siteOrigin).href,siteName:"collectez.org",locale:"fr_CD",type:"website",images},
  twitter:{card:"summary_large_image",title,description:summary,images:images.map(i=>i.url)}};
}
export function campaignMetadata(c:Campaign):Metadata{
 const cover=c.gallery?.[0]?.variants;const variant=cover?.find(v=>v.width>=1280)||cover?.at(-1);
 return pageMetadata(c.title,c.description,publicCampaignPath(c),variant?.url);
}
