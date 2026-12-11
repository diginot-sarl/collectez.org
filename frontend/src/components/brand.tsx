import Link from "next/link";
import {MageIcon} from "@/components/mage-icon";
export function Brand({inverse=false}:{inverse?:boolean}){
 return <Link href="/" className={"inline-flex items-center gap-2 text-xl font-bold tracking-[-.055em] "+(inverse?"text-white":"text-foreground")} aria-label="collectez.org — Accueil"><span className="grid size-9 place-items-center rounded-full bg-primary text-primary-foreground"><MageIcon name="heart-fill" className="size-5"/></span><span>collectez<span className={inverse?"text-neutral-400":"text-muted-foreground"}>.org</span></span></Link>
}
