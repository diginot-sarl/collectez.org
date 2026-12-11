"use client";
import { Icon, addCollection } from "@iconify/react";
import { icons } from "@iconify-json/mage";
addCollection(icons);
export function MageIcon({name,className}: {name:string;className?:string}) {
 return <Icon icon={`mage:${name}`} aria-hidden="true" className={className}/>;
}
