import Link from "next/link";
import {Brand} from "@/components/brand";
export function SiteFooter(){return <footer className="shell print:hidden my-6 rounded-[28px] bg-[#101210] p-7 text-white md:p-12">
 <div className="grid gap-9 md:grid-cols-[1.5fr_1fr_1fr]">
 <div><Brand inverse/><p className="mt-4 max-w-xs text-sm leading-relaxed text-neutral-300">Ensemble, donnons vie aux causes qui comptent. Une plateforme de solidarité pour la République démocratique du Congo.</p></div>
 <nav aria-label="Explorer" className="flex flex-col gap-3 text-sm"><h2 className="font-semibold">Explorer</h2><Link className="text-neutral-300 hover:underline" href="/campaigns">Les cagnottes</Link><Link className="text-neutral-300 hover:underline" href="/how-it-works">Comment ça marche</Link></nav>
 <nav aria-label="À propos de collectez.org" className="flex flex-col gap-3 text-sm"><h2 className="font-semibold">Informations</h2><Link className="text-neutral-300 hover:underline" href="/about">À propos</Link><Link className="text-neutral-300 hover:underline" href="/faq">Questions fréquentes</Link><Link className="text-neutral-300 hover:underline" href="/my-account/support">Assistance</Link><Link className="text-neutral-300 hover:underline" href="/terms">Conditions d’utilisation</Link><Link className="text-neutral-300 hover:underline" href="/privacy">Confidentialité</Link></nav></div>
 <div className="mt-10 flex flex-wrap justify-between gap-3 border-t border-white/20 pt-5 text-xs text-neutral-300"><span>collectez.org · Tous droits réservés.</span><span>République démocratique du Congo</span></div>
 </footer>}
