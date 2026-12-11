import {notFound} from "next/navigation";
import {OrganizationPanel} from "@/components/organization-panel";
export const metadata={title:"Gestion de l’organisation",robots:{index:false,follow:false}};
export default async function Page({params}:{params:Promise<{id:string}>}){const {id}=await params;const n=Number(id);if(!/^\d+$/.test(id)||!Number.isSafeInteger(n)||n<1)notFound();return <OrganizationPanel id={n}/>}
