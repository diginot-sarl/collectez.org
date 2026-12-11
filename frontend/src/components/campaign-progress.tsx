export function CampaignProgress({collected,goal}:{collected:string;goal:string}){
 const ratio=Number(goal)>0?Number(collected)/Number(goal)*100:0;
 const percent=Math.max(0,Math.min(100,ratio));
 return <div role="progressbar" aria-label="Progression de la collecte" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(percent)} aria-valuetext={Math.round(ratio)+" % de l’objectif"} className="h-2 overflow-hidden rounded-full bg-[#173b2c]"><div className="h-full rounded-full bg-primary" style={{width:`${percent}%`}}/></div>
}
