import {notFound} from "next/navigation";
import {getCampaign} from "@/lib/campaigns";
import {CheckoutForm} from "@/components/checkout-form";
export const dynamic="force-dynamic";
export const metadata={title:"Contribution",robots:{index:false,follow:false},referrer:"no-referrer" as const};
export default async function Page({params}:{params:Promise<{slug:string}>}){const {slug}=await params;const c=await getCampaign(slug);if(!c)notFound();return <main className="shell section"><h1 className="mb-6 text-center text-2xl font-bold tracking-tight">{c.title}</h1><CheckoutForm slug={c.slug} currency={c.currency}/></main>}
