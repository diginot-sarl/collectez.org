import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva("inline-flex items-center justify-center gap-2 rounded-xl font-semibold transition-colors focus-visible:outline-2 disabled:pointer-events-none disabled:opacity-50", {
 variants: { variant: { default: "bg-primary text-primary-foreground hover:bg-[#b6dc66]", outline: "border border-border bg-background hover:bg-secondary" }, size: { sm: "h-9 px-3 text-xs", default: "h-11 px-5 text-sm", lg: "h-13 px-7 text-base", icon: "size-11" } },
 defaultVariants: {variant:"default",size:"default"}
});
function Button({className, variant, size, asChild=false, ...props}: React.ComponentProps<"button"> & VariantProps<typeof buttonVariants> & {asChild?:boolean}) {
 const Comp=asChild?Slot:"button";
 return <Comp className={cn(buttonVariants({variant,size,className}))} {...props}/>;
}
export {Button,buttonVariants};
