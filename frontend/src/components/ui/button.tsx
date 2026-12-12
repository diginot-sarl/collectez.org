import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva("inline-flex items-center justify-center gap-2 rounded-xl font-semibold leading-tight transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 disabled:pointer-events-none disabled:opacity-50", {
 variants: { variant: { default: "bg-primary text-primary-foreground hover:bg-[#b6dc66]", outline: "border border-border bg-background hover:bg-secondary" }, size: { sm: "min-h-9 px-3 py-2 text-xs", default: "min-h-11 px-5 py-2 text-sm", lg: "min-h-13 px-6 py-3 text-base", icon: "size-11" } },
 defaultVariants: {variant:"default",size:"default"}
});
function Button({className, variant, size, asChild=false, ...props}: React.ComponentProps<"button"> & VariantProps<typeof buttonVariants> & {asChild?:boolean}) {
 const Comp=asChild?Slot:"button";
 return <Comp className={cn(buttonVariants({variant,size,className}))} {...props}/>;
}
export {Button,buttonVariants};
