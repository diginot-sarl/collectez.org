import {MySupport} from "@/components/support-center";
export const metadata={title:"Assistance",robots:{index:false,follow:false}};
export default async function Page({searchParams}:{searchParams:Promise<{campaign?:string;code?:string}>}){const s=await searchParams;return <MySupport initialCampaign={typeof s.campaign==="string"?s.campaign:""} initialCode={typeof s.code==="string"?s.code:""}/>}
