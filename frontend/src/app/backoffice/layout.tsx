import {BackofficeShell} from "@/components/backoffice-shell";
export const metadata={title:"Administration",robots:{index:false,follow:false},referrer:"no-referrer" as const};
export default function Layout({children}:{children:React.ReactNode}){return <BackofficeShell>{children}</BackofficeShell>}
