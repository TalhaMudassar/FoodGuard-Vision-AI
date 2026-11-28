"use client";

import { useState } from "react";
import { apiAnalyzeFood } from "@/utils/api";
import { useAuthContext } from "@/context/AuthContext";

export function useFoodPrediction() {
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const { setCreditsRemaining, refreshUser } = useAuthContext();

  const analyze = async (imageFile, district = "Lahore", healthCondition = "", tehsil = "") => {
    if (!imageFile) {
      setError("Please select or drop an image file first.");
      return null;
    }

    setAnalyzing(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("image", imageFile);
      if (district) {
        formData.append("district", district);
      }
      if (tehsil) {
        formData.append("tehsil", tehsil);
      }
      if (healthCondition) {
        formData.append("health_condition", healthCondition);
      }

      const data = await apiAnalyzeFood(formData);
      setResult(data);

      if (data?.credits_left !== undefined) {
        setCreditsRemaining(data.credits_left);
      } else {
        refreshUser();
      }

      return data;
    } catch (err) {
      const msg = err.message || "Failed to analyze food image. Please try again.";
      setError(msg);
      return null;
    } finally {
      setAnalyzing(false);
    }
  };

  const resetResult = () => {
    setResult(null);
    setError(null);
  };

  return {
    analyze,
    analyzing,
    result,
    error,
    resetResult,
  };
}

export default useFoodPrediction;
