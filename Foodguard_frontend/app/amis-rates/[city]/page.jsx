import AmisCityView from "@/components/prices/AmisCityView";
import { deslugifyCity } from "@/utils/punjabCities";
import { constructMetadata } from "@/utils/seoMetadata";

export async function generateMetadata({ params }) {
  const resolvedParams = await params;
  const cityName = deslugifyCity(resolvedParams.city);
  return constructMetadata({
    title: `${cityName} AMIS Mandi Wholesale Rates • Agriculture Marketing Punjab`,
    description: `Access today's official wholesale mandi prices for fruits, vegetables, and grains in ${cityName} from Agriculture Marketing Information Service (amis.pk). 100% free daily data.`,
    canonicalUrl: `/amis-rates/${resolvedParams.city}`,
  });
}

export default async function AmisCityPage({ params }) {
  const resolvedParams = await params;
  const cityName = deslugifyCity(resolvedParams.city);

  return <AmisCityView initialCity={cityName} />;
}
