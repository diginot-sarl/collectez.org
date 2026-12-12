import Link from "next/link";
import {getCatalog,getCategories,type CatalogQuery} from "@/lib/campaigns";
import {pageMetadata,noIndex} from "@/lib/seo";
import {CampaignCard} from "@/components/campaign-card";
import {Button} from "@/components/ui/button";
import {MageIcon} from "@/components/mage-icon";
export async function generateMetadata({searchParams}:{searchParams:Promise<Record<string,string|string[]|undefined>>}){const p=await searchParams;const m=pageMetadata("Les cagnottes","Découvrez les causes solidaires et les projets à soutenir en RDC.","/campaigns");return Object.values(p).some(Boolean)?{...m,robots:noIndex}:m}
export const dynamic="force-dynamic";
function single(v:string|string[]|undefined){return typeof v==="string"?v:""}
export default async function Campaigns({searchParams}:{searchParams:Promise<Record<string,string|string[]|undefined>>}){
 const params=await searchParams;
 const query:CatalogQuery={q:single(params.q).slice(0,150),category:single(params.category).slice(0,50),sort:single(params.sort),page:single(params.page)};
 if(!["popular","oldest"].includes(query.sort||""))query.sort="";
 const page= /^\d+$/.test(query.page||"")?Math.max(1,Number(query.page)):1;
 query.page=String(page);
 const [data,categories]=await Promise.all([getCatalog(query),getCategories()]);
 const pages=data?Math.max(1,Math.ceil(data.count/24)):1;
 const current=page>pages?1:page;
 function pageUrl(n:number){const p=new URLSearchParams();for(const [k,v] of Object.entries({...query,page:String(n)}))if(v)p.set(k,v);return "/campaigns?"+p.toString();}
 return <main className="shell section">
  <header className="max-w-3xl"><p className="mb-3 text-sm font-semibold text-[#51732a]">La solidarité en action</p><h1 className="text-4xl font-bold tracking-[-.045em] md:text-6xl">Des causes qui comptent.</h1><p className="mt-4 text-muted-foreground">Découvrez les cagnottes et soutenez les projets qui vous tiennent à cœur.</p></header>
  <form action="/campaigns" className="mt-8 grid min-w-0 gap-3 rounded-2xl border border-border bg-secondary p-4 sm:grid-cols-2 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)_minmax(0,1fr)_auto] lg:items-end">
   <label className="grid gap-2 text-sm font-medium">Rechercher<span className="relative"><input name="q" defaultValue={query.q} maxLength={150} placeholder="Titre, cause, organisation..." className="h-11 w-full rounded-xl border border-border bg-white pl-4 pr-10 font-normal"/><MageIcon name="search" className="pointer-events-none absolute right-3 top-3 size-5 text-muted-foreground"/></span></label>
   <label className="grid gap-2 text-sm font-medium">Catégorie<select name="category" defaultValue={query.category} className="h-11 min-w-0 w-full rounded-xl border border-border bg-card px-3 font-normal"><option value="">Toutes les catégories</option>{categories?.map(c=><option key={c.slug} value={c.slug}>{c.name}</option>)}</select></label>
   <label className="grid gap-2 text-sm font-medium">Trier par<select name="sort" defaultValue={query.sort} className="h-11 min-w-0 w-full rounded-xl border border-border bg-card px-3 font-normal"><option value="">Les plus récentes</option><option value="popular">Les plus soutenues</option><option value="oldest">Les plus anciennes</option></select></label>
   <Button type="submit">Rechercher</Button>
  </form>
  {categories===null&&<p className="mt-2 text-sm text-muted-foreground">Catégories temporairement indisponibles.</p>}
  <div className="mt-9 flex items-center justify-between gap-3"><p className="text-sm text-muted-foreground">{data?data.count+" cagnotte"+(data.count!==1?"s":""):""}</p>{(query.q||query.category||query.sort)&&<Link href="/campaigns" className="text-sm font-medium underline">Réinitialiser les filtres</Link>}</div>
  <div className="mt-5">{data===null?<p role="status" className="rounded-2xl bg-secondary p-8">Le service est momentanément indisponible.</p>:data.results.length===0?<div className="rounded-2xl bg-secondary p-10 text-center"><h2 className="text-xl font-semibold">Aucune cagnotte trouvée</h2><p className="mt-2 text-muted-foreground">Essayez de modifier vos critères de recherche.</p><Button variant="outline" asChild className="mt-4"><Link href="/campaigns">Toutes les cagnottes</Link></Button></div>:<div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">{data.results.map(c=><CampaignCard campaign={c} key={c.slug}/>)}</div>}</div>
  {data&&pages>1&&<nav aria-label="Pagination" className="mt-10 flex items-center justify-center gap-4">{current>1&&<Button asChild variant="outline"><Link href={pageUrl(current-1)}>Précédent</Link></Button>}<span className="text-sm">Page {current} sur {pages}</span>{current<pages&&<Button asChild variant="outline"><Link href={pageUrl(current+1)}>Suivant</Link></Button>}</nav>}
 </main>
}
