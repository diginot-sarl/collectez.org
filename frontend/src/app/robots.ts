import type {MetadataRoute} from "next";
import {siteOrigin,indexable} from "@/lib/seo";
export default function robots():MetadataRoute.Robots{return indexable?{rules:{userAgent:"*",allow:"/",disallow:["/api/","/admin/","/my-account/","/backoffice/","/organizations/","/payment/","/login","/signup","/verify-email","/reset-password","/forgot-password","/accept-invitation"]},sitemap:siteOrigin+"/sitemap.xml"}:{rules:{userAgent:"*",disallow:"/"}}}
