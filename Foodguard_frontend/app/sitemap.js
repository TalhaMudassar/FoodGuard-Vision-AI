import { PUNJAB_DISTRICTS, slugifyCity } from "@/utils/punjabCities";

export default async function sitemap() {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  const now = new Date();

  const staticRoutes = [
    "",
    "/about",
    "/psba-prices",
    "/amis-rates",
    "/login",
    "/register",
  ].map((route) => ({
    url: `${siteUrl}${route}`,
    lastModified: now,
    changeFrequency: route.includes("prices") || route.includes("rates") ? "daily" : "weekly",
    priority: route === "" ? 1.0 : 0.8,
  }));

  const psbaCityRoutes = PUNJAB_DISTRICTS.map((city) => ({
    url: `${siteUrl}/psba-prices/${slugifyCity(city)}`,
    lastModified: now,
    changeFrequency: "daily",
    priority: 0.85,
  }));

  const amisCityRoutes = PUNJAB_DISTRICTS.map((city) => ({
    url: `${siteUrl}/amis-rates/${slugifyCity(city)}`,
    lastModified: now,
    changeFrequency: "daily",
    priority: 0.85,
  }));

  return [...staticRoutes, ...psbaCityRoutes, ...amisCityRoutes];
}
