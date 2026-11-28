"use client";

import { useState, useRef, useEffect } from "react";
import { PUNJAB_DISTRICTS_AND_CITIES, findDistrictForCity } from "@/utils/punjabCities";

export default function FoodScannerDropzone({
  onAnalyze,
  analyzing = false,
  selectedDistrict = "Lahore",
  onDistrictChange,
}) {
  const [dragActive, setDragActive] = useState(false);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [selectedCity, setSelectedCity] = useState(selectedDistrict || "Lahore");
  const [healthCondition, setHealthCondition] = useState("");
  const fileInputRef = useRef(null);

  // Sync selectedCity if selectedDistrict changes externally
  useEffect(() => {
    if (selectedDistrict && findDistrictForCity(selectedCity) !== selectedDistrict) {
      setSelectedCity(selectedDistrict);
    }
  }, [selectedDistrict]);

  // Restore pending image if returning from signup/login
  useEffect(() => {
    try {
      const savedImage = sessionStorage.getItem("pending_scan_image");
      const savedName = sessionStorage.getItem("pending_scan_name");
      if (savedImage && !selectedFile) {
        fetch(savedImage)
          .then((res) => res.blob())
          .then((blob) => {
            const file = new File([blob], savedName || "food.jpg", { type: blob.type });
            setSelectedFile(file);
            setPreviewUrl(savedImage);
            sessionStorage.removeItem("pending_scan_image");
            sessionStorage.removeItem("pending_scan_name");
          })
          .catch(() => {});
      }
    } catch {}
  }, []);

  const handleCityChange = (cityName) => {
    setSelectedCity(cityName);
    const resolvedDistrict = findDistrictForCity(cityName);
    if (onDistrictChange) {
      onDistrictChange(resolvedDistrict, cityName);
    }
  };

  // Clipboard paste listener (Ctrl+V / Cmd+V)
  useEffect(() => {
    const handlePaste = (e) => {
      const items = e.clipboardData?.items;
      if (!items) return;
      for (let i = 0; i < items.length; i++) {
        if (items[i].type.indexOf("image") !== -1) {
          const blob = items[i].getAsFile();
          if (blob) {
            handleFileSelect(blob);
          }
        }
      }
    };
    window.addEventListener("paste", handlePaste);
    return () => window.removeEventListener("paste", handlePaste);
  }, []);

  const handleFileSelect = (file) => {
    if (!file) return;
    if (file.size > 20 * 1024 * 1024) {
      alert("Image is larger than 20 MB. Please choose a smaller file.");
      return;
    }
    setSelectedFile(file);
    const objectUrl = URL.createObjectURL(file);
    setPreviewUrl(objectUrl);
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const clearSelectedImage = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!selectedFile) return;
    const resolvedDistrict = findDistrictForCity(selectedCity);
    onAnalyze(selectedFile, resolvedDistrict, healthCondition, selectedCity);
  };

  return (
    <div
      className="pix-card food-scanner-card"
      style={{
        padding: "2rem",
        background: "#ffffff",
        maxWidth: "820px",
        margin: "0 auto",
      }}
    >
      <form onSubmit={handleSubmit}>
        {/* Top Controls: City Selector & Optional Health Focus */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 220px), 1fr))",
            gap: "1rem",
            marginBottom: "1.5rem",
          }}
        >
          <div>
            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.45rem",
                fontSize: "0.82rem",
                fontWeight: 700,
                color: "var(--text-main)",
                marginBottom: "0.4rem",
                textTransform: "uppercase",
                letterSpacing: "0.03em",
              }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/location.jpg"
                alt="Location"
                style={{
                  width: "18px",
                  height: "18px",
                  objectFit: "cover",
                  borderRadius: "4px",
                }}
              />
              <span>Punjab City / Market</span>
            </label>
            <select
              value={selectedCity}
              onChange={(e) => handleCityChange(e.target.value)}
              className="form-select"
              style={{ width: "100%" }}
            >
              {Object.entries(PUNJAB_DISTRICTS_AND_CITIES).map(([dist, cities]) => (
                <optgroup key={dist} label={`District: ${dist}`}>
                  {cities.map((city) => (
                    <option key={`${dist}-${city}`} value={city}>
                      {city}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
          </div>

          <div>
            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: "0.45rem",
                fontSize: "0.82rem",
                fontWeight: 700,
                color: "var(--text-main)",
                marginBottom: "0.4rem",
                textTransform: "uppercase",
                letterSpacing: "0.03em",
              }}
            >
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/assets/health.jpg"
                alt="Health"
                style={{
                  width: "18px",
                  height: "18px",
                  objectFit: "cover",
                  borderRadius: "4px",
                }}
              />
              <span>Dietary/Health Focus (Optional)</span>
            </label>
            <input
              type="text"
              placeholder="e.g., Diabetes, Hypertension, Uric Acid"
              value={healthCondition}
              onChange={(e) => setHealthCondition(e.target.value)}
              className="form-input"
            />
          </div>
        </div>

        {/* Dropzone Area */}
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => !previewUrl && fileInputRef.current?.click()}
          className={`dropzone-inner-area ${previewUrl ? "has-preview" : ""}`}
          style={{
            border: `2px dashed ${dragActive ? "var(--primary-emerald)" : previewUrl ? "#10B981" : "var(--border-light)"}`,
            borderRadius: "var(--radius-xl)",
            background: dragActive ? "var(--emerald-subtle)" : previewUrl ? "#f8fafc" : "#fafcff",
            textAlign: "center",
            cursor: previewUrl ? "default" : "pointer",
            position: "relative",
            transition: "all 0.2s ease",
            padding: previewUrl ? "1.5rem" : "2.5rem 1.5rem",
          }}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept="image/png, image/jpeg, image/jpg, image/webp, image/heic"
            style={{ display: "none" }}
            onChange={(e) => e.target.files && handleFileSelect(e.target.files[0])}
          />

          {previewUrl ? (
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "1rem" }}>
              <div
                style={{
                  position: "relative",
                  width: "100%",
                  maxWidth: "100%",
                  borderRadius: "var(--radius-lg)",
                  border: "1px solid var(--border-light)",
                  background: "#ffffff",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  padding: "0.85rem",
                  boxShadow: "0 1px 4px rgba(0, 0, 0, 0.04)",
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={previewUrl}
                  alt="Food Scan Preview"
                  style={{
                    maxWidth: "100%",
                    maxHeight: "min(480px, 65vh)",
                    width: "auto",
                    height: "auto",
                    objectFit: "contain",
                    borderRadius: "calc(var(--radius-lg) - 4px)",
                    display: "block",
                    boxShadow: "0 2px 10px rgba(0, 0, 0, 0.08)",
                  }}
                />
              </div>

              <div
                style={{
                  display: "flex",
                  gap: "0.75rem",
                  alignItems: "center",
                  flexWrap: "wrap",
                  justifyContent: "center",
                  paddingTop: "0.25rem",
                }}
              >
                <span
                  style={{
                    fontSize: "0.85rem",
                    color: "var(--text-muted)",
                    fontWeight: 500,
                    background: "#ffffff",
                    padding: "0.35rem 0.85rem",
                    borderRadius: "9999px",
                    border: "1px solid var(--border-light)",
                  }}
                >
                  📷 {selectedFile?.name || "Food Photo"} ({(selectedFile?.size ? (selectedFile.size / (1024 * 1024)).toFixed(2) : "0.00")} MB)
                </span>

                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="btn-outline"
                  style={{
                    padding: "0.35rem 0.85rem",
                    fontSize: "0.8rem",
                    color: "var(--primary-emerald)",
                    borderColor: "var(--emerald-border)",
                    background: "var(--emerald-subtle)",
                    fontWeight: 600,
                    borderRadius: "9999px",
                    cursor: "pointer",
                    transition: "all 0.15s ease",
                  }}
                >
                  📁 Change Photo
                </button>

                <button
                  type="button"
                  onClick={clearSelectedImage}
                  className="btn-outline"
                  style={{
                    padding: "0.35rem 0.85rem",
                    fontSize: "0.8rem",
                    color: "#dc2626",
                    borderColor: "#fecaca",
                    background: "#fef2f2",
                    fontWeight: 600,
                    borderRadius: "9999px",
                    cursor: "pointer",
                    transition: "all 0.15s ease",
                  }}
                >
                  ✕ Remove
                </button>
              </div>
            </div>
          ) : (
            <div>
              <div
                style={{
                  width: "68px",
                  height: "68px",
                  margin: "0 auto 1.25rem",
                  borderRadius: "16px",
                  background: "#f0fdf4",
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  boxShadow: "0 4px 14px rgba(16, 185, 129, 0.15)",
                  overflow: "hidden",
                  border: "1px solid rgba(16, 185, 129, 0.2)",
                }}
              >
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src="/assets/camera_search_bar.jpg"
                  alt="AI Camera Search"
                  style={{
                    width: "100%",
                    height: "100%",
                    objectFit: "cover",
                    display: "block",
                  }}
                />
              </div>
              <h3 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "0.4rem" }}>
                Drag your food image here or <span style={{ color: "var(--primary-emerald)", textDecoration: "underline" }}>Click to Browse</span>
              </h3>
              <p
                style={{
                  fontSize: "0.88rem",
                  color: "var(--text-muted)",
                  maxWidth: "540px",
                  margin: "0 auto",
                  lineHeight: 1.5,
                }}
              >
                Supported formats: PNG, JPG, HEIC, WEBP (&lt;20 MB) • Or paste from clipboard (Ctrl+V / Cmd+V)
              </p>
            </div>
          )}
        </div>

        {/* Submit Button */}
        <div style={{ marginTop: "1.5rem", textAlign: "center" }}>
          <button
            type="submit"
            disabled={!selectedFile || analyzing}
            className="btn-primary"
            style={{
              padding: "0.9rem 2.5rem",
              fontSize: "1.05rem",
              fontWeight: 700,
              width: "100%",
              maxWidth: "340px",
            }}
          >
            {analyzing ? (
              <>
                <span className="btn-spinner" />
                Analyzing Freshness & Prices...
              </>
            ) : (
              "Start Recognizing"
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
