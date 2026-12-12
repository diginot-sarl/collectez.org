import {notFound,permanentRedirect} from "next/navigation";
import {getCampaign,publicCampaignPath} from "@/lib/campaigns";
import {campaignMetadata,noIndex} from "@/lib/seo";
import {CampaignDetailView} from "@/components/campaign-detail-view";
export const dynamic="force-dynamic";
export async function generateMetadata({params}:{params:Promise<{slug:string}>}){
 const {slug}=await params;const c=await getCampaign(slug);return c?campaignMetadata(c):{title:"Cagnotte introuvable",robots:noIndex};
}
export default async function Page({params}:{params:Promise<{slug:string}>}){
 const {slug}=await params;const c=await getCampaign(slug);if(!c)notFound();
 if(c.organization_handle)permanentRedirect(publicCampaignPath(c));
 return <CampaignDetailView campaign={c}/>;
}
