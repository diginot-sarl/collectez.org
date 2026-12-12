import {CampaignEditor} from "@/components/campaign-editor";
export const metadata={title:"Créer une cagnotte",robots:{index:false,follow:false}};
export default async function Page({searchParams}:{searchParams:Promise<{organization?:string}>}){const q=await searchParams;const n=Number(q.organization);return <CampaignEditor organizationId={Number.isSafeInteger(n)&&n>0?n:null}/>}
