import {MageIcon} from "@/components/mage-icon";
export const questions=[
 ["Qu’est-ce qu’une cagnotte solidaire ?","Une cagnotte permet de réunir des contributions autour d’un objectif commun : santé, éducation, entraide ou projet communautaire."],
 ["Dois-je créer un compte pour contribuer ?","Le parcours de contribution est conçu pour permettre un don sans compte. Les paiements ne sont pas encore activés sur cette version."],
 ["Qui peut créer une cagnotte ?","La création est prévue pour les particuliers et les organisations représentées par un utilisateur inscrit. Un compte et un numéro de réception congolais seront obligatoires pour publier."],
 ["Comment puis-je partager une cagnotte ?","Ouvrez une cagnotte publique et utilisez Copier, Partager ou WhatsApp pour transmettre son lien."],
 ["Quelles devises seront disponibles ?","Le service de paiement ePayLink documente les devises USD et CDF. Les moyens effectivement activés seront affichés lors du paiement."],
 ["Où la plateforme sera-t-elle disponible ?","La première version est destinée à la République démocratique du Congo."],
];
export function FaqList({limit}:{limit?:number}){return <div className="divide-y divide-border border-y border-border">{questions.slice(0,limit??questions.length).map(([q,a])=><details key={q} className="group py-5"><summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-medium [&::-webkit-details-marker]:hidden">{q}<MageIcon name="plus" className="size-5 shrink-0 transition-transform group-open:rotate-45"/></summary><p className="mt-3 max-w-3xl text-sm leading-relaxed text-muted-foreground">{a}</p></details>)}</div>}
