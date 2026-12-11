import {EmailActionForm} from "@/components/email-action-form";
export const metadata={title:"Vérification email",robots:{index:false,follow:false},referrer:"no-referrer" as const};
export default function Page(){return <EmailActionForm mode="verify"/>}
