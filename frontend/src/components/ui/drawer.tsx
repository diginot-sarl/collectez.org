"use client";
import {useEffect,useId,useRef,type ReactNode} from "react";
import {Button} from "@/components/ui/button";
import {MageIcon} from "@/components/mage-icon";
export function Drawer({title,close,children,busy=false}:{title:string;close:()=>void;children:ReactNode;busy?:boolean}){
 const ref=useRef<HTMLDialogElement>(null),heading=useId();
 useEffect(()=>{
  const el=ref.current;if(!el)return;
  const previous=document.activeElement;
  const overflow=document.body.style.overflow;
  el.showModal();document.body.style.overflow="hidden";
  return()=>{if(el.open)el.close();document.body.style.overflow=overflow;if(previous instanceof HTMLElement&&previous.isConnected)previous.focus()};
 },[]);
 return <dialog ref={ref} aria-labelledby={heading} onCancel={e=>{e.preventDefault();if(!busy)close()}} className="fixed inset-y-0 left-auto right-0 m-0 h-dvh max-h-dvh w-full max-w-lg overflow-y-auto border-l border-border bg-card p-0 text-foreground shadow-xl backdrop:bg-black/45">
 <div className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-border bg-card px-5 py-4 sm:px-6"><h2 id={heading} className="text-lg font-bold tracking-tight">{title}</h2><Button type="button" variant="outline" size="icon" disabled={busy} onClick={close} aria-label="Fermer"><MageIcon name="close" className="size-5"/></Button></div>
 <div className="px-5 pb-8 pt-2 sm:px-6">{children}</div>
 </dialog>
}
