import Link from "next/link";
export function SiteFooter(){return <footer className="shell my-6 rounded-3xl bg-[#111411] p-8 text-white md:p-12">
 <div className="flex flex-wrap justify-between gap-8"><div><p className="text-xl font-bold">collectez.org</p><p className="mt-2 max-w-xs text-sm text-neutral-300">Ensemble, donnons vie aux causes qui comptent.</p></div><nav className="flex flex-col gap-3 text-sm"><Link href="/campaigns">Les cagnottes</Link><Link href="/#comment">Comment ça marche</Link></nav></div>
 <p className="mt-10 border-t border-white/20 pt-5 text-xs text-neutral-300">collectez.org · République démocratique du Congo</p>
 </footer>}
