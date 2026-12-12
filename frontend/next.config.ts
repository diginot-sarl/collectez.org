import type { NextConfig } from "next";

// Browser API calls use the same origin. API_BASE_URL remains server-side.
const apiBase = (process.env.API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");
const config: NextConfig = {
  poweredByHeader: false,
  async headers() {
    return [{source:"/:path*",headers:[{key:"Referrer-Policy",value:"strict-origin"},{key:"X-Content-Type-Options",value:"nosniff"},{key:"X-Frame-Options",value:"DENY"},{key:"Permissions-Policy",value:"camera=(), microphone=(), geolocation=()"},{key:"Content-Security-Policy",value:"object-src 'none'; base-uri 'self'; frame-ancestors 'none'"}]},...["my-account","backoffice","organizations","login","signup","verify-email","reset-password","forgot-password","accept-invitation"].map(path=>({source:"/"+path+"/:path*",headers:[{key:"X-Robots-Tag",value:"noindex, nofollow"},{key:"Cache-Control",value:"no-store"},{key:"Referrer-Policy",value:"no-referrer"}]})),{source:"/payment/:path*",headers:[
      {key:"X-Robots-Tag",value:"noindex, nofollow"},
      {key:"Referrer-Policy",value:"no-referrer"},
      {key:"Cache-Control",value:"no-store"},
      {key:"Content-Security-Policy",value:"frame-src https://checkout-uat.epaie.link; object-src 'none'; base-uri 'self'; frame-ancestors 'none'"},
    ]}];
  },
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: apiBase + "/:path*/" }];
  },
};
export default config;
