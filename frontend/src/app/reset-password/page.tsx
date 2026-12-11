import {EmailActionForm} from "@/components/email-action-form";
export const metadata={title:"Réinitialisation du mot de passe",robots:{index:false,follow:false},referrer:"no-referrer" as const};
export default function Page(){return <EmailActionForm mode="reset"/>}
