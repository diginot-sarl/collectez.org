import {notFound} from "next/navigation";
import {CampaignEditor} from "@/components/campaign-editor";
export const metadata={title:"Gérer ma cagnotte",robots:{index:false,follow:false}};
export default async function Page({params}:{params:Promise<{id:string}>}){const {id}=await params;const n=Number(id);if(!/^\d+$/.test(id)||!Number.isSafeInteger(n)||n<1)notFound();return <CampaignEditor id={n}/>}
