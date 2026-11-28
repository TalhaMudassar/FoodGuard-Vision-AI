"use client";

export default function HowItWorksSection() {
  const steps = [
    {
      number: "01",
      tag: "STEP 1",
      title: "Upload & Select City",
      image: "/assets/step1_upload_city.jpg",
      description:
        "Upload a food photograph (or paste from clipboard via Ctrl+V) and select your target Punjab district from the verified government list.",
    },
    {
      number: "02",
      tag: "STEP 2",
      title: "Identify & Check Freshness",
      image: "/assets/step2_check_freshness.jpg",
      description:
        "Computer vision evaluates surface discoloration, moisture balance, structural integrity, and spoilage risk factors in real time.",
    },
    {
      number: "03",
      tag: "STEP 3",
      title: "Analyze Macros & Official Rates",
      image: "/assets/step3_macros_rates.jpg",
      description:
        "Review estimated calories, protein, carbs, fat, food safety guidelines, and live official prices from PSBA Sahulat Bazaars and AMIS Mandis.",
    },
  ];

  return (
    <section style={{ padding: "5rem 0", background: "transparent" }}>
      <div className="container">
        <div style={{ textAlign: "center", marginBottom: "3.5rem" }}>
          <div className="pill-badge pill-emerald" style={{ marginBottom: "0.75rem" }}>
            Platform Workflow
          </div>
          <h2 style={{ fontSize: "2.3rem", fontWeight: 800, marginBottom: "0.6rem", letterSpacing: "-0.02em" }}>
            How Does FoodGuard Work?
          </h2>
          <p style={{ color: "var(--text-muted)", fontSize: "1.05rem", maxWidth: "620px", margin: "0 auto", lineHeight: 1.6 }}>
            Food safety intelligence combined with official Punjab government market rates in three simple steps.
          </p>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 280px), 1fr))",
            gap: "2rem",
          }}
        >
          {steps.map((step) => (
            <div
              key={step.number}
              className="pix-card responsive-card"
              style={{
                padding: "1.75rem",
                background: "#ffffff",
                display: "flex",
                flexDirection: "column",
                transition: "transform 0.25s ease, box-shadow 0.25s ease",
              }}
            >
              {/* Card Top Meta */}
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  marginBottom: "1.25rem",
                }}
              >
                <span
                  style={{
                    fontSize: "0.75rem",
                    fontWeight: 700,
                    letterSpacing: "0.08em",
                    color: "var(--primary-emerald)",
                    background: "var(--emerald-subtle)",
                    border: "1px solid var(--emerald-border)",
                    padding: "0.3rem 0.75rem",
                    borderRadius: "var(--radius-pill)",
                  }}
                >
                  {step.tag}
                </span>
                <span
                  style={{
                    fontFamily: "var(--font-heading)",
                    fontSize: "1.85rem",
                    fontWeight: 800,
                    color: "#cbd5e1",
                  }}
                >
                  {step.number}
                </span>
              </div>

              {/* 3D High-Level Illustration */}
              <div
                style={{
                  width: "100%",
                  height: "205px",
                  borderRadius: "16px",
                  overflow: "hidden",
                  marginBottom: "1.25rem",
                  background: "linear-gradient(135deg, rgba(16, 185, 129, 0.05) 0%, rgba(56, 189, 248, 0.05) 100%)",
                  border: "1px solid rgba(226, 232, 240, 0.9)",
                  boxShadow: "0 4px 16px rgba(0, 0, 0, 0.04)",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={step.image}
                  alt={step.title}
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                    display: "block",
                    transition: "transform 0.3s ease",
                  }}
                  onMouseEnter={(e) => (e.currentTarget.style.transform = "scale(1.04)")}
                  onMouseLeave={(e) => (e.currentTarget.style.transform = "scale(1)")}
                />
              </div>

              {/* Title & Description */}
              <h3
                style={{
                  fontSize: "1.25rem",
                  fontWeight: 800,
                  marginBottom: "0.6rem",
                  color: "var(--text-main)",
                  letterSpacing: "-0.01em",
                }}
              >
                {step.title}
              </h3>
              <p
                style={{
                  fontSize: "0.92rem",
                  color: "var(--text-body)",
                  lineHeight: 1.6,
                  marginTop: "auto",
                }}
              >
                {step.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
