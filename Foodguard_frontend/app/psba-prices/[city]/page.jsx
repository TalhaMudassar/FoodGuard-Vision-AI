import PsbaCityView from "@/components/prices/PsbaCityView";
import { deslugifyCity } from "@/utils/punjabCities";
import { constructMetadata } from "@/utils/seoMetadata";

export async function generateMetadata({ params }) {
  const resolvedParams = await params;
  const cityName = deslugifyCity(resolvedParams.city);
  return constructMetadata({
    title: `${cityName} PSBA Sahulat Bazaar Daily Prices • Official Punjab Rates`,
    description: `Check today's official Punjab Sahulat Bazaars Authority (PSBA) subsidized prices for vegetables, chicken, fruits, and staples in ${cityName}. 100% free daily data.`,
    canonicalUrl: `/psba-prices/${resolvedParams.city}`,
  });
}

export default async function PsbaCityPage({ params }) {
  const resolvedParams = await params;
  const cityName = deslugifyCity(resolvedParams.city);

  return <PsbaCityView initialCity={cityName} />;
}
