export function constructMetadata({
  title = "FoodGuard • AI Food Freshness & Official Punjab Mandi Rates",
  description = "Identify foods instantly with AI. Check clinical freshness, calories, macros, and live official Punjab Sahulat Bazaar (PSBA) and AMIS Mandi prices.",
  image = "/og-image.png",
  canonicalUrl = "/",
  noIndex = false,
} = {}) {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  const fullUrl = `${siteUrl}${canonicalUrl}`;

  return {
    title: {
      default: title,
      template: "%s | FoodGuard Punjab",
    },
    description,
    metadataBase: new URL(siteUrl),
    alternates: {
      canonical: fullUrl,
    },
    robots: {
      index: !noIndex,
      follow: !noIndex,
      googleBot: {
        index: !noIndex,
        follow: !noIndex,
      },
    },
    openGraph: {
      title,
      description,
      url: fullUrl,
      siteName: "FoodGuard Punjab",
      images: [
        {
          url: image,
          width: 1200,
          height: 630,
          alt: title,
        },
      ],
      locale: "en_PK",
      type: "website",
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: [image],
      creator: "@FoodGuardPK",
    },
  };
}

export function generateBreadcrumbSchema(items) {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map((item, index) => ({
      "@type": "ListItem",
      position: index + 1,
      name: item.name,
      item: `${siteUrl}${item.url}`,
    })),
  };
}

export function generateFaqSchema(faqs) {
  return {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: faqs.map((faq) => ({
      "@type": "Question",
      name: faq.question,
      acceptedAnswer: {
        "@type": "Answer",
        text: faq.answer,
      },
    })),
  };
}
