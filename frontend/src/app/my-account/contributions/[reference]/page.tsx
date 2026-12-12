import {notFound} from "next/navigation";
import {ContributionDetail} from "@/components/contribution-detail";
export const metadata={title:"Détail de contribution",robots:{index:false,follow:false}};
export default async function Page({params}:{params:Promise<{reference:string}>}){const {reference}=await params;if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(reference))notFound();return <ContributionDetail reference={reference}/>}
