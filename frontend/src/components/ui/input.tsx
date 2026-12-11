import * as React from "react";
import {cn} from "@/lib/utils";
export function Input({className,...props}:React.ComponentProps<"input">){return <input className={cn("h-12 w-full rounded-xl border border-border bg-white px-4 text-sm outline-none placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50",className)} {...props}/>}
