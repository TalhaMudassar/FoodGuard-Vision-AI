"use client";

import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { apiGetLatestPrices } from "@/utils/api";

const PriceContext = createContext(null);

export function PriceProvider({ children }) {
  const [selectedDistrict, setSelectedDistrict] = useState("Lahore");
  const [selectedTehsil, setSelectedTehsil] = useState("Lahore");
  const [latestPrices, setLatestPrices] = useState([]);
  const [loadingPrices, setLoadingPrices] = useState(false);
  const [pricesError, setPricesError] = useState(null);

  const fetchPrices = useCallback(async (district = selectedDistrict, source = "ALL") => {
    setLoadingPrices(true);
    setPricesError(null);
    try {
      const data = await apiGetLatestPrices(district, source);
      if (Array.isArray(data)) {
        setLatestPrices(data);
      } else if (data?.prices && Array.isArray(data.prices)) {
        setLatestPrices(data.prices);
      } else if (data?.items && Array.isArray(data.items)) {
        setLatestPrices(data.items);
      } else {
        setLatestPrices([]);
      }
    } catch (err) {
      console.warn("Error fetching prices:", err);
      setPricesError(err.message || "Failed to load prices");
    } finally {
      setLoadingPrices(false);
    }
  }, [selectedDistrict]);

  useEffect(() => {
    fetchPrices(selectedDistrict);
  }, [selectedDistrict, fetchPrices]);

  return (
    <PriceContext.Provider
      value={{
        selectedDistrict,
        setSelectedDistrict,
        selectedTehsil,
        setSelectedTehsil,
        latestPrices,
        loadingPrices,
        pricesError,
        refreshPrices: fetchPrices,
      }}
    >
      {children}
    </PriceContext.Provider>
  );
}

export function usePriceContext() {
  const context = useContext(PriceContext);
  if (!context) {
    throw new Error("usePriceContext must be used within a PriceProvider");
  }
  return context;
}
