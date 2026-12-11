import {FaqList} from "@/components/faq-list";
export const metadata={title:"Questions fréquentes"};
export default function FAQ(){return <main className="shell section"><header className="mb-9 max-w-3xl"><h1 className="text-4xl font-bold tracking-[-.045em] md:text-6xl">Questions fréquentes.</h1><p className="mt-4 text-muted-foreground">Retrouvez les réponses aux questions essentielles sur collectez.org.</p></header><FaqList/></main>}
