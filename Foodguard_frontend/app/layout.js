import "./globals.css";
import { AuthProvider } from "@/context/AuthContext";
import { PriceProvider } from "@/context/PriceContext";
import Navbar from "@/components/navbar/Navbar";
import Footer from "@/components/footer/Footer";
import { constructMetadata } from "@/utils/seoMetadata";

export const metadata = constructMetadata();

export const viewport = {
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="icon" href="/favicon.ico" sizes="any" />
      </head>
      <body suppressHydrationWarning>
        <AuthProvider>
          <PriceProvider>
            <div style={{ display: "flex", flexDirection: "column", minHeight: "100vh" }}>
              <Navbar />
              <main style={{ flex: "1 0 auto" }}>{children}</main>
              <Footer />
            </div>
          </PriceProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
