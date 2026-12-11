"use client";
import {Button} from "@/components/ui/button";
export default function ErrorPage({reset}:{error:Error;reset:()=>void}){return <main className="shell section"><h1 className="text-3xl font-bold">Service momentanément indisponible</h1><Button className="mt-5" onClick={reset}>Réessayer</Button></main>}
