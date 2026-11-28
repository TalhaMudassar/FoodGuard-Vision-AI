"use client";

export default function BuyCreditsBanner() {
  const handleCopyEmail = () => {
    navigator.clipboard.writeText("talhamudassar200@gmail.com");
    alert("Email copied to clipboard: talhamudassar200@gmail.com");
  };

  return (
    <section style={{ padding: "3rem 0", background: "transparent" }}>
      <div className="container">
        <div
          className="pix-card responsive-card"
          style={{
            background: "linear-gradient(135deg, #0f172a 0%, #1e293b 100%)",
            color: "#ffffff",
            padding: "3rem 2.5rem",
            borderRadius: "var(--radius-2xl)",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            textAlign: "center",
            position: "relative",
            overflow: "hidden",
            boxShadow: "var(--shadow-xl)",
          }}
        >
          <div
            style={{
              position: "absolute",
              top: "-50px",
              right: "-50px",
              width: "200px",
              height: "200px",
              borderRadius: "50%",
              background: "rgba(16, 185, 129, 0.15)",
              filter: "blur(40px)",
              pointerEvents: "none",
            }}
          />

          <div
            className="pill-badge"
            style={{
              background: "rgba(16, 185, 129, 0.2)",
              color: "#34d399",
              border: "1px solid rgba(16, 185, 129, 0.4)",
              marginBottom: "1rem",
              fontWeight: 700,
            }}
          >
            Commercial &amp; Bulk Quotas
          </div>

          <h2
            style={{
              fontFamily: "var(--font-heading)",
              fontSize: "clamp(1.4rem, 4vw, 2rem)",
              fontWeight: 800,
              color: "#ffffff",
              marginBottom: "0.75rem",
              maxWidth: "650px",
            }}
          >
            Need Extra AI Scan Credits or Enterprise Access?
          </h2>

          <p
            style={{
              color: "#cbd5e1",
              fontSize: "1rem",
              maxWidth: "620px",
              lineHeight: 1.6,
              marginBottom: "2rem",
            }}
          >
            For purchasing additional credit packages, bulk organizational access, or technical support, contact us directly at:
          </p>

          <div style={{ display: "flex", flexWrap: "wrap", gap: "1rem", justifyContent: "center", width: "100%" }}>
            <a
              href="mailto:talhamudassar200@gmail.com"
              className="btn-primary"
              style={{
                fontSize: "clamp(0.85rem, 3.5vw, 1rem)",
                padding: "0.85rem 1.4rem",
                textDecoration: "none",
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                gap: "0.6rem",
                maxWidth: "100%",
                wordBreak: "break-word",
              }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/email.jpg"
                alt="Email"
                style={{
                  width: "18px",
                  height: "18px",
                  objectFit: "cover",
                  borderRadius: "4px",
                  display: "inline-block",
                }}
              />
              <span>Email talhamudassar200@gmail.com</span>
            </a>

            <button
              type="button"
              onClick={handleCopyEmail}
              className="btn-outline"
              style={{
                background: "rgba(255, 255, 255, 0.1)",
                color: "#ffffff",
                borderColor: "rgba(255, 255, 255, 0.2)",
                padding: "0.85rem 1.5rem",
                display: "inline-flex",
                alignItems: "center",
                gap: "0.55rem",
                cursor: "pointer",
              }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/clipboard.jpg"
                alt="Copy"
                style={{
                  width: "16px",
                  height: "16px",
                  objectFit: "cover",
                  borderRadius: "4px",
                  display: "inline-block",
                }}
              />
              <span>Copy Email Address</span>
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
