import {notFound} from "next/navigation";
import {getCampaign} from "@/lib/campaigns";
import {campaignMetadata} from "@/lib/seo";
import {CampaignDetailView} from "@/components/campaign-detail-view";
export const dynamic="force-dynamic";
type Params=Promise<{organizer:string;slug:string}>;
async function load(params:Params){
 const {organizer,slug}=await params;
 if(!/^@[a-z0-9-]{3,60}$/.test(organizer))notFound();
 const c=await getCampaign(slug);
 if(!c||c.organization_handle!==organizer.slice(1))notFound();
 return c;
}
export async function generateMetadata({params}:{params:Params}){
 const c=await load(params);return campaignMetadata(c);
}
export default async function Page({params}:{params:Params}){return <CampaignDetailView campaign={await load(params)}/>}
