import {EmailActionForm} from "@/components/email-action-form";
export const metadata={title:"Mot de passe oublié",robots:{index:false,follow:false},referrer:"no-referrer" as const};
export default function Page(){return <EmailActionForm mode="forgot"/>}
