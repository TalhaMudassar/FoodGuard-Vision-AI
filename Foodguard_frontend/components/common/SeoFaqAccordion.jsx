"use client";

import { useState } from "react";
import { generateFaqSchema } from "@/utils/seoMetadata";

const FAQS = [
  {
    question: "What is FoodGuard?",
    answer:
      "FoodGuard is an AI-powered food recognition, clinical nutrition, and agricultural price intelligence platform designed specifically for Punjab, Pakistan. It identifies fresh whole and prepared foods from images, calculates macronutrients and freshness status, and cross-references today's live commodity rates from Punjab Sahulat Bazaars Authority (PSBA) and Agriculture Marketing Information Service (AMIS).",
  },
  {
    question: "How does the AI assess food freshness and spoilage?",
    answer:
      "Our computer vision models evaluate visual indicators such as surface discoloration, cellular wilting, texture consistency, oxidation, and moisture degradation. The system categorizes items into FRESH, MODERATE, or SPOILED, accompanied by clinical storage and safe cooking recommendations.",
  },
  {
    question: "Are PSBA prices and AMIS mandi rates free to check?",
    answer:
      "Yes. 100% of the daily market prices from Punjab Sahulat Bazaars Authority (PSBA) and Agriculture Marketing Information Service (AMIS) across all 36 Punjab districts are completely free to view, filter, and search without requiring any login or payment.",
  },
  {
    question: "What is the difference between PSBA rates and AMIS mandi rates?",
    answer:
      "PSBA (Punjab Sahulat Bazaars Authority) rates represent official government-regulated and subsidized retail prices enforced in dedicated Sahulat Bazaars across Punjab tehsils to combat inflation. AMIS (Agriculture Marketing Information Service) rates reflect daily wholesale and retail transactions directly from Punjab's wholesale Fruit & Vegetable Markets (Sabzi Mandis) and Grain Markets.",
  },
  {
    question: "Can AI food freshness predictions replace physical inspection?",
    answer:
      "No. AI vision analysis evaluates external visual characteristics and cannot detect internal bacterial pathogens, invisible chemical contaminants, or non-visible spoilage. Users must always cross-validate with physical inspection (smell, touch, internal temperature check) before consuming food.",
  },
  {
    question: "How many free AI scans do users receive each day?",
    answer:
      "Every registered user receives 5 free AI scans per day. The credit quota automatically resets every night at 00:00 PKT (Asia/Karachi).",
  },
  {
    question: "How do I purchase extra scan credits or get enterprise API access?",
    answer:
      "For purchasing extra AI scan credits, bulk organizational quotas, or custom API integration, contact us directly at talhamudassar200@gmail.com.",
  },
];

export default function SeoFaqAccordion() {
  const [openIndex, setOpenIndex] = useState(0);
  const faqSchema = generateFaqSchema(FAQS);

  const toggle = (idx) => {
    setOpenIndex(openIndex === idx ? -1 : idx);
  };

  return (
    <section style={{ padding: "4.5rem 0", background: "transparent" }}>
      {/* Inject Structured JSON-LD Schema for Google SEO */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(faqSchema) }}
      />

      <div className="container" style={{ maxWidth: "860px" }}>
        <div style={{ textAlign: "center", marginBottom: "3rem" }}>
          <div className="pill-badge pill-blue" style={{ marginBottom: "0.75rem" }}>
            Frequently Asked Questions
          </div>
          <h2 style={{ fontSize: "2.2rem", fontWeight: 800, marginBottom: "0.6rem" }}>
            Everything You Need to Know
          </h2>
          <p style={{ color: "var(--text-muted)", fontSize: "1rem" }}>
            Got questions about Punjab market rates, freshness evaluation, or data sources?
          </p>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {FAQS.map((faq, index) => {
            const isOpen = openIndex === index;
            return (
              <div
                key={index}
                className="pix-card"
                style={{
                  background: "#ffffff",
                  overflow: "hidden",
                  transition: "all 0.2s ease",
                }}
              >
                <button
                  type="button"
                  onClick={() => toggle(index)}
                  className="faq-toggle-btn"
                  style={{
                    width: "100%",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "1.35rem 1.75rem",
                    background: "none",
                    border: "none",
                    textAlign: "left",
                    cursor: "pointer",
                    gap: "1rem",
                  }}
                >
                  <span
                    style={{
                      fontSize: "1.05rem",
                      fontWeight: 700,
                      color: isOpen ? "var(--primary-emerald)" : "var(--text-main)",
                      transition: "color 0.15s ease",
                    }}
                  >
                    {faq.question}
                  </span>
                  <span
                    style={{
                      fontSize: "1.3rem",
                      fontWeight: 600,
                      color: "var(--text-muted)",
                      transform: isOpen ? "rotate(180deg)" : "rotate(0deg)",
                      transition: "transform 0.2s ease",
                    }}
                  >
                    ↓
                  </span>
                </button>

                {isOpen && (
                  <div
                    className="faq-content-body"
                    style={{
                      padding: "0 1.75rem 1.5rem 1.75rem",
                      fontSize: "0.93rem",
                      lineHeight: 1.65,
                      color: "var(--text-body)",
                      borderTop: "1px solid #f1f5f9",
                      paddingTop: "1rem",
                    }}
                  >
                    {faq.answer}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
