import Link from "next/link";
import {HowItWorksSteps} from "@/components/how-it-works-steps";
import {Button} from "@/components/ui/button";
export const metadata={title:"Comment ça marche"};
export default function HowItWorks(){return <main className="shell section"><header className="max-w-3xl"><h1 className="text-4xl font-bold tracking-[-.045em] md:text-6xl">La solidarité en trois étapes.</h1></header><section className="mt-9"><HowItWorksSteps/></section><section className="mt-10 rounded-2xl border border-border p-7 md:p-10"><h2 className="text-2xl font-bold">Contribuer à une cagnotte</h2><p className="mt-3 max-w-3xl leading-relaxed text-muted-foreground">Consultez les cagnottes publiées et partagez celles qui vous tiennent à cœur. Le paiement par modale ePayLink sera accessible sans compte après validation de son intégration.</p><Button asChild className="mt-6"><Link href="/campaigns">Explorer les cagnottes</Link></Button></section></main>}
