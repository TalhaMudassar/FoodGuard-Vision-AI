"use client";

import { useState, useEffect, useCallback } from "react";
import { apiGetLatestPrices, apiGetAmisDistrictPrices, apiGetPsbaCityPrices } from "@/utils/api";
import { normalizeDistrictForApi } from "@/utils/punjabCities";
import { classifyCommodity } from "@/utils/commodityClassifier";

export function usePunjabPrices(initialDistrict = "Lahore", initialSource = "ALL", initialTehsil = "") {
  const [district, setDistrict] = useState(initialDistrict);
  const [source, setSource] = useState(initialSource);
  const [tehsil, setTehsil] = useState(initialTehsil);
  const [prices, setPrices] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  // Sync state if controlled/parent props change
  useEffect(() => {
    if (initialDistrict && initialDistrict !== district) {
      setDistrict(initialDistrict);
    }
  }, [initialDistrict]);

  useEffect(() => {
    if (initialTehsil !== undefined && initialTehsil !== tehsil) {
      setTehsil(initialTehsil);
    }
  }, [initialTehsil]);

  const loadPrices = useCallback(async (targetDist = district, targetSource = source, targetTehsil = tehsil) => {
    setLoading(true);
    setError(null);
    const apiDistrict = normalizeDistrictForApi(targetDist);
    try {
      if (targetSource === "PSBA") {
        const data = await apiGetPsbaCityPrices(apiDistrict);
        const rawList = [];

        // PSBA returns prices grouped by categories: { "Vegetables": [...], "Fruits": [...], ... }
        if (data?.categories && typeof data.categories === "object") {
          Object.entries(data.categories).forEach(([categoryName, catItems]) => {
            if (Array.isArray(catItems)) {
              catItems.forEach((r) => {
                rawList.push({
                  ...r,
                  categoryName,
                });
              });
            }
          });
        } else if (Array.isArray(data?.records)) {
          rawList.push(...data.records);
        } else if (Array.isArray(data?.prices)) {
          rawList.push(...data.prices);
        } else if (Array.isArray(data)) {
          rawList.push(...data);
        }

        const records = rawList.map((r) => ({
          id: r.id,
          commodity: r.commodity?.name || r.commodity_name || r.commodity || `Commodity #${r.commodity_id}`,
          category: classifyCommodity(r.commodity?.name || r.commodity_name || r.commodity, r.category || r.categoryName || r.commodity?.category),
          source: "PSBA",
          district: data?.city_name || targetDist,
          tehsil: data?.city_name || targetDist,
          min_price: r.price !== null && r.price !== undefined ? r.price : null,
          max_price: r.market_price !== null && r.market_price !== undefined ? r.market_price : r.price,
          modal_price: r.price !== null && r.price !== undefined ? r.price : null,
          unit: r.commodity?.unit || r.unit || "kg",
          price_date: r.price_date || data?.price_date || "Today",
        }));

        setPrices(records);
        setLastUpdated(data?.price_date || (records.length > 0 && records[0].price_date) || "Today");
      } else if (targetSource === "AMIS") {
        const data = await apiGetAmisDistrictPrices(apiDistrict, targetTehsil);
        const rawList = Array.isArray(data?.prices)
          ? data.prices
          : Array.isArray(data?.records)
          ? data.records
          : Array.isArray(data)
          ? data
          : [];

        const records = rawList.map((r) => ({
          id: r.id,
          commodity: r.commodity?.name || r.commodity_name || r.commodity || `Commodity #${r.commodity_id}`,
          category: classifyCommodity(r.commodity?.name || r.commodity_name || r.commodity, r.category || r.commodity?.category),
          source: "AMIS",
          district: r.district_name || data?.district_name || targetDist,
          tehsil: r.tehsil_name || targetDist,
          min_price: r.min_price !== null && r.min_price !== undefined ? r.min_price : null,
          max_price: r.max_price !== null && r.max_price !== undefined ? r.max_price : null,
          modal_price: r.modal_price !== null && r.modal_price !== undefined ? r.modal_price : null,
          unit: r.commodity?.unit || r.unit || "Kg",
          price_date: r.price_date || data?.price_date || "Today",
          is_inherited: r.is_inherited,
        }));

        // Sort commodities: items with active prices appear first
        records.sort((a, b) => {
          const aHasPrice = a.modal_price !== null || a.min_price !== null;
          const bHasPrice = b.modal_price !== null || b.min_price !== null;
          if (aHasPrice && !bHasPrice) return -1;
          if (!aHasPrice && bHasPrice) return 1;
          return (a.commodity || "").localeCompare(b.commodity || "");
        });

        setPrices(records);
        setLastUpdated(data?.price_date || (records.length > 0 && records[0].price_date) || "Today");
      } else {
        // Source === "ALL" or default unified prices
        const data = await apiGetLatestPrices(apiDistrict, "ALL", targetTehsil);
        const rawList = Array.isArray(data?.prices)
          ? data.prices
          : Array.isArray(data?.items)
          ? data.items
          : Array.isArray(data)
          ? data
          : [];

        const items = rawList.map((r, idx) => ({
          id: r.id || idx,
          commodity: r.commodity || r.commodity_name || `Commodity #${r.commodity_id}`,
          category: classifyCommodity(r.commodity || r.commodity_name, r.category),
          source: r.source || "Punjab Market",
          district: r.district || targetDist,
          tehsil: r.tehsil || targetDist,
          min_price: r.min_price !== null && r.min_price !== undefined ? r.min_price : null,
          max_price: r.max_price !== null && r.max_price !== undefined ? r.max_price : null,
          modal_price: r.modal_price !== null && r.modal_price !== undefined ? r.modal_price : null,
          unit: r.unit || "Kg",
          price_date: r.price_date || data?.active_trading_date || "Today",
        }));

        // Sort: active rates first
        items.sort((a, b) => {
          const aHasPrice = a.modal_price !== null || a.min_price !== null;
          const bHasPrice = b.modal_price !== null || b.min_price !== null;
          if (aHasPrice && !bHasPrice) return -1;
          if (!aHasPrice && bHasPrice) return 1;
          return (a.commodity || "").localeCompare(b.commodity || "");
        });

        setPrices(items);
        setLastUpdated(data?.active_trading_date || (items.length > 0 && items[0].price_date) || "Today");
      }
    } catch (err) {
      console.warn("Failed to load Punjab prices:", err);
      setError(err.message || "Failed to load market prices");
      setPrices([]);
    } finally {
      setLoading(false);
    }
  }, [district, source, tehsil]);

  useEffect(() => {
    loadPrices(district, source, tehsil);
  }, [district, source, tehsil, loadPrices]);

  return {
    district,
    setDistrict,
    source,
    setSource,
    tehsil,
    setTehsil,
    prices,
    loading,
    error,
    lastUpdated,
    reload: loadPrices,
  };
}

export default usePunjabPrices;
